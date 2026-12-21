"""Where our AI's close calls were, from kept positions (<stem>.pos.jsonl from scripts/keep_flight.py): each pair under
900 ft apart that came within 1.1 of its minimum (2.5 NM if both established within 10 NM, else 3), away from the
runway, at its closest."""
import json, math, sys
ELEV = 202
for stem in sys.argv[1:]:
    best = {}
    for line in open(stem + ".pos.jsonl"):
        f = json.loads(line)
        ac = [(cs, v) for cs, v in f.items() if not cs.startswith("_") and cs != "t"]
        for i in range(len(ac)):
            for j in range(i + 1, len(ac)):
                (ca, a), (cb, b) = ac[i], ac[j]
                if abs(a[2] - b[2]) >= 900:
                    continue
                if any(v[0] < 2 and abs(v[1]) < 1 and v[2] < ELEV + 1000 for v in (a, b)):
                    continue
                d = math.hypot(a[12] - b[12], a[13] - b[13])
                m = 2.5 if (a[6] == "esta" and b[6] == "esta" and 0 <= a[0] <= 10 and 0 <= b[0] <= 10) else 3.0
                r = d / m
                p = tuple(sorted((ca, cb)))
                if r < 1.1 and r < best.get(p, (9,))[0]:
                    best[p] = (r, d, abs(a[2] - b[2]), a, b, f["t"])
    for p, (r, d, dv, a, b, t) in sorted(best.items(), key=lambda x: x[1][5]):
        print(f"{stem.split('/')[-1]} t={t}s {p[0]}/{p[1]}: {d:.2f} NM ({r:.2f}), {dv:.0f} ft apart, {a[2]:.0f}/{b[2]:.0f} ft, "
              f"{a[6]}/{b[6]}, along {a[0]:.1f}/{b[0]:.1f} beside {a[1]:+.1f}/{b[1]:+.1f}, hdg {a[5]:.0f}/{b[5]:.0f}")
