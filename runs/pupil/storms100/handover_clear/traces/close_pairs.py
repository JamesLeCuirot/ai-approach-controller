"""Every pair of arrivals (and arrival with departure or other traffic) within 3.2 NM and 1,000 ft in kept positions,
one line per episode with its closest point. python close_pairs.py <stem>"""
import json, math, sys
rows = [json.loads(l) for l in open(sys.argv[1] + ".pos.jsonl")]
ep = {}
for r in rows:
    ac = [(k, v[12], v[13], v[2], v[6]) for k, v in r.items() if isinstance(v, list) and len(v) > 15]
    ac += [(d[0], d[1], d[2], d[3], "dep") for d in r["_dep"]]
    ac += [(d[0], d[1], d[2], d[3], "oth") for d in r["_oth"]]
    for i in range(len(ac)):
        for j in range(i + 1, len(ac)):
            a, b = ac[i], ac[j]
            if a[4] == "oth" and b[4] in ("oth", "dep") or a[4] == "dep" and b[4] in ("oth", "dep"):
                continue
            h = math.hypot(a[1] - b[1], a[2] - b[2]); v = abs(a[3] - b[3])
            if h < 3.2 and v < 1000:
                key = (r["_part"], tuple(sorted((a[0], b[0]))))
                e = ep.setdefault(key, [r["t"], r["t"], 99, 0, "", ""])
                e[1] = r["t"]
                if h < e[2]:
                    e[2], e[3], e[4], e[5] = round(h, 2), v, f"{a[0]} {a[4]} {a[3]}", f"{b[0]} {b[4]} {b[3]}"
for (part, pair), e in sorted(ep.items(), key=lambda x: x[1][0]):
    print(part, e[0], "-", e[1], pair, "closest", e[2], "NM", e[3], "ft |", e[4], "|", e[5])
