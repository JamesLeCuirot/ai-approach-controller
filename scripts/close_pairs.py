"""Pairs of arrivals inside 3 NM (2.5 NM both on the localiser within 10 NM) and 1,000 ft in a kept flight's positions,
the scoring's way (frames every 4 s), with when each such spell began and the pair's state. python close_pairs.py <stem>"""
import json, math, sys
rows = [json.loads(l) for l in open(sys.argv[1] + ".pos.jsonl")]
open_ = {}
for r in rows:
    if r["t"] % 4:
        continue
    cs = [(k, v) for k, v in r.items() if not k.startswith("_") and k != "t"]
    now = set()
    for i in range(len(cs)):
        for j in range(i + 1, len(cs)):
            (a, va), (b, vb) = cs[i], cs[j]
            d = math.hypot(va[0] - vb[0], va[1] - vb[1]); dz = abs(va[2] - vb[2])
            loc = va[6] == "esta" and vb[6] == "esta"
            near = max(abs(va[0]), abs(vb[0]))
            lim = 2.5 if (loc and near < 10) else 3.0
            if loc and near < 2:
                continue
            if d < lim and dz < 1000:
                key = (r["_part"], *sorted((a, b)))
                now.add(key)
                if key not in open_:
                    open_[key] = r["t"]
                    print(f"part {r['_part']} t {r['t']:5} {a} {va[6]} {va[2]:.0f}ft {va[3]:+.0f} | {b} {vb[6]} {vb[2]:.0f}ft {vb[3]:+.0f} | {d:.1f} NM {dz:.0f} ft")
    for k in [k for k in open_ if k not in now and k[0] == r["_part"]]:
        del open_[k]
