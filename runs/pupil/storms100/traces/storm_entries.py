"""Each entry into a storm cell in a storm trace (keep_storm.py): who, when, where, what it was doing, which cell
and how it was moving, and the instructions it had in the three minutes before. python storm_entries.py <stem>..."""
import json, math, sys
sys.path.insert(0, "/home/user/aac-chstd-fly")
from approach.sim.storms import cell_at
for stem in sys.argv[1:]:
    rows = [json.loads(l) for l in open(stem + ".pos.jsonl")]
    ev = [json.loads(l) for l in open(stem + ".events.jsonl")]
    try:
        cells = json.load(open(stem + ".cells.json"))
    except Exception:
        cells = []
    print(f"=== {stem.rsplit('/',1)[1]}: {len(cells)} cells", [(round(c['x'],1), round(c['y'],1), c['r'], round(c.get('vx',0)), round(c.get('vy',0))) for c in cells])
    seen_out, was_in = set(), set()
    for r in rows:
        now_in = {cs for cs, v in r.items() if not cs.startswith("_") and cs != "t" and isinstance(v, list) and len(v) > 15 and v[15]}
        alls = {cs for cs, v in r.items() if not cs.startswith("_") and cs != "t" and isinstance(v, list)}
        for cs in sorted((now_in - was_in) & seen_out):
            v = r[cs]; t = r["t"]
            near = []
            for c in cells:
                at = cell_at(c, t)
                if at: near.append((round(math.hypot(v[12]-at[0], v[13]-at[1]) - at[2], 1), round(math.degrees(math.atan2(c.get('vx',0), c.get('vy',0))) % 360), round(math.hypot(c.get('vx',0), c.get('vy',0)))))
            print(f"  t {t} {cs}: {v[6]} fix {v[8] or v[14]} alt {v[2]} hdg {v[5]} cas {v[4]} at ({v[12]},{v[13]}) | cells (edge dist, drift dir, kt) {near}")
            for e in ev:
                if e.get("part") == r.get("_part") and t - 180 <= e["t"] <= t and e["kind"] in ("instruction", "blocked") and cs in e["text"]:
                    print(f"      {round(e['t'])} {e['kind']:11} {e['text'][:120]}")
        was_in = now_in
        seen_out |= alls - now_in
