"""A live hour flown again with the package up to one look for a way straight in, and there each way in tried with
many sets of crews, with what became of the aircraft in every copy (where it met the line, how fast and how high,
whether it landed or went around and why).
Usage: way_lab.py <hour> <callsign> <t of the look> [n crews]"""
import json, math, random, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from approach.ai import env as env_module, pupil as pm
from approach.airports import egkk
from approach.live import shadow as sh
from approach.data.gfs import fetch_for_airport

hour, target, T = sys.argv[1], sys.argv[2], int(sys.argv[3])
N = int(sys.argv[4]) if len(sys.argv) > 4 else 6
from approach.ai import lookahead as la
orig_instrument = la._instrument
def instrument(env, log):
    orig_instrument(env, log)
    adv = env._advance
    log["why"], log["prof"] = [], {}
    def _advance(seconds):
        r, events = adv(seconds)
        t = round(env.session.t)
        for e in events:
            if e.get("cs") == target and (e["kind"] in ("go_around", "stable_check", "landed") or "captured" in e.get("text", "")):
                v = next((v for v in env.session.world.views() if v.cs == target), None)
                log["why"].append(f"{t} {e.get('text', e['kind'])[len(target) + 1:][:60]}" + (f" [{v.alt_ft:.0f} ft {v.cas_kt:.0f} kt]" if v is not None else ""))
        return r, events
    env._advance = _advance
la._instrument = instrument

out = Path("runs/shadow") / hour
pupil = sh.network("kept"); planner = sh.teacher_of(pupil)
env_module.MAX_SKIP = 0
info = json.loads((out / "run.json").read_text()); t0 = info["t0_epoch"]
airport = egkk.load()
judged = sh.handovers(out, airport, t0)
now_utc = datetime.fromtimestamp(t0, tz=timezone.utc)
wind = fetch_for_airport(now_utc, airport, earlier_runs=3)
env = sh.ShadowEnv(planner=planner, level_margin_ft=300)
env.start(info["runway"], wind, wind.source, now_utc.date().isoformat(), (info["minutes"] + sh.SETTLE_MIN) * 60, 1, "way lab")
flight = pm.take_over(env, pm.load_model(pupil), rng=random.Random(1), steady=pm.STEADY)
tries = pm.Trying(env, flight, workers=2, seed=1, quicker=True, way_in=True, shorter=True, catch_ft=300.0, way_slowed=True)
orig = tries._way_made
done_lab = []
def way_made(v, t, seeds, base, first, cands, safe, way, slopes):
    if v.cs == target and round(t) == T and not done_lab:
        done_lab.append(1)
        crews = list(seeds) + [random.Random(seeds[0] + 7919 * (k + 1)).randrange(1 << 30) for k in range(N - len(seeds))]
        print(f"LOOK t={t:.0f} {v.cs}: along {v.along:.1f} lateral {v.lateral:.1f} alt {v.alt_ft:.0f} cas {v.cas_kt:.0f} gs {v.gs_kt:.0f}; way {json.dumps(way)}", flush=True)
        bases = tries._fly([(s, None) for s in crews], pm.WAY_HORIZON_S)
        print("  nothing changed:", flush=True)
        for s, b in zip(crews, bases):
            print(f"    crews {s % 1000:3d}: score {tries.score(b):7.2f} harm {tries._harm(b):4.1f} | {'; '.join(b.get('why', []))}", flush=True)
        extra = [c for c in EXTRA(v, cands)] if EXTRA else []
        ONLY = [int(x) for x in sys.argv[5].split(",")] if len(sys.argv) > 5 else None
        for k, cand in enumerate(list(cands) + extra):
            if ONLY is not None and k not in ONLY:
                continue
            import os
            if os.environ.get("SLOW_ONLY"):
                slow_r = tries._fly([(crews[0], list(cand) + [(v.cs, 7, 0, 0.0)])], pm.WAY_HORIZON_S)[0]
                print(f"  way {k} slow crew only: gain {tries.score(slow_r) - tries.score(bases[0]):+6.2f} {json.dumps(tries._trouble_of(slow_r, v.cs, bases[0]))} losses {slow_r['losses']} gaps {slow_r['gaps']} ga {slow_r['go_arounds']} left {slow_r.get('left_area')} late {slow_r.get('late')} | {'; '.join(slow_r.get('why', []))[:300]}", flush=True)
                continue
            res = tries._fly([(s, cand) for s in crews] + [(crews[0], list(cand) + [(v.cs, 7, 0, 0.0)])], pm.WAY_HORIZON_S)
            label = ("slowed" if any(c[1] == 9 for c in cand) else "as it was") + (" + room" if any(c[0] != v.cs for c in cand) else "")
            ok = sum(1 for r, b in zip(res[:-1], bases) if safe(r, b))
            gain = float(np.mean([tries.score(r) - tries.score(b) for r, b in zip(res[:-1], bases)]))
            print(f"  way {k} ({label}; {[(c[1], c[2], round(c[3])) for c in cand]}): safe with {ok} of {len(crews)} crews; mean gain {gain:+.2f}", flush=True)
            for s, r, b in zip(crews + ["slow"], res, bases + [bases[0]]):
                tr = tries._trouble_of(r, v.cs, b)
                print(f"    crews {s if s == 'slow' else s % 1000:>4}: gain {tries.score(r) - tries.score(b):+6.2f} {json.dumps(tr)} losses {r['losses']} gaps {r['gaps']} ga {r['go_arounds']} (unchanged: {b['losses']} {b['gaps']} {b['go_arounds']}) | {'; '.join(r.get('why', []))[:230]}", flush=True)
        raise SystemExit(0)
    return orig(v, t, seeds, base, first, cands, safe, way, slopes)
tries._way_made = way_made
EXTRA = None
keep = np.zeros(env.action_space.shape, dtype=np.int64)
todo = list(judged)
while True:
    s = env.session
    while todo and todo[0]["t"] - t0 <= s.t + sh.STEP_S:
        r = todo.pop(0)
        env.add_arrival(r["sim_callsign"], r["type"] or "A320", r, r["t"] - t0)
    tries.look()
    _, _, done, _, _ = env.step(keep)
    if done or (not todo and s.released == len(s.pending) and not s.world.pilots and s.t > 60):
        break
