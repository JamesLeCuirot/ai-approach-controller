"""For an out-of-turn pair (leaver, earlier) at a fix: at the moment the leaver was last given a level before it
began to hold, each one's distance to the fix and level then, and whether "ahead" (AHEAD_NM) would have refused it.
python ahead_gap.py <stem> <leaver> <earlier> <fix> <hold_start>   (run from a checkout, PYTHONPATH=.)"""
import json, math, sys
from approach.ai import pupil as P
stem, lv, ea, fix, t0 = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5])
ap = P.airport()
fixes = getattr(ap, "fixes", None) or {}
fx, fy = ap.xy(fixes[fix] if fix in fixes else ap.holds[fix].position)
ev = [json.loads(l) for l in open(stem + ".events.jsonl")]
alts = [e for e in ev if e.get("cs") == lv and e.get("kind") == "instruction" and e.get("instr") == "altitude" and e["t"] <= t0]
rows = sorted((json.loads(l) for l in open(stem + ".pos.jsonl")), key=lambda r: r["t"])
for a in alts[-2:]:
    r = min(rows, key=lambda r: abs(r["t"] - a["t"]))
    L, E = r.get(lv), r.get(ea)
    d = lambda v: math.hypot(v[0] - fx, v[1] - fy) if v else None
    print(f"{stem.split('/')[-1]} {lv} told {a['value']} at {a['t']}: {lv} {d(L):.1f} NM at {L[2]:.0f} | {ea} "
          f"{(f'{d(E):.1f} NM at {E[2]:.0f} mode {E[6]} fix {E[8]}') if E else 'not in yet'}")
