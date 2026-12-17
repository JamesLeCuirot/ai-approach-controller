"""For each cell entry in storm traces: seconds since its aircraft was handed over, and how deep it went."""
import json, math, sys
sys.path.insert(0, "/home/user/aac-chstd-fly")
from approach.sim.storms import cell_at
for s in sys.argv[1:]:
    ev = [json.loads(l) for l in open(s + ".events.jsonl")]; cells = json.load(open(s + ".cells.json"))
    rows = [json.loads(l) for l in open(s + ".pos.jsonl")]
    seen_out, was, entries = set(), set(), {}
    for r in rows:
        now = {cs for cs, v in r.items() if isinstance(v, list) and len(v) > 15 and v[15]}
        for cs in (now - was) & seen_out:
            tk = [e["t"] for e in ev if e["kind"] == "takeover" and e.get("cs") == cs]
            entries[(cs, r["t"])] = [r["t"] - (tk[0] if tk else 0), 0.0, r[cs][6]]
        for (cs, t0), e in entries.items():
            if cs in now and r["t"] >= t0:
                v = r[cs]
                d = min((math.hypot(v[12] - a[0], v[13] - a[1]) - a[2]) for a in (cell_at(c, r["t"]) for c in cells) if a)
                e[1] = min(e[1], d)
        was = now; seen_out |= {cs for cs, v in r.items() if isinstance(v, list)} - now
    for (cs, t0), (since, deep, ph) in sorted(entries.items(), key=lambda x: x[0][1]):
        print(f"{s.rsplit('/',1)[1]} {cs} entered at {t0}: {since:.0f} s after handover, deepest {-deep:.2f} NM inside, {ph}")
