"""Where the real controllers' close calls on the 120 test hours were (and their pairs within 4/3), from the frames."""
import math, sys
from datetime import date, datetime, timezone
from approach import benchmark, scoring
from approach.airports import egkk
from approach.data.arrivals import load_day
from approach.data.real_sessions import real_session

want = None if len(sys.argv) < 2 else {int(x) for x in sys.argv[1].split(",")}
airport, days = egkk.load(), {}
for s in benchmark.test_sessions():
    if want is not None and s["id"] not in want:
        continue
    d, h = s["hour"]
    if d not in days:
        days[d] = load_day(date.fromisoformat(d), "EGKK")
    start = datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp() + h * 3600 + s["offset_s"]
    rlog = real_session(days[d], airport, start, start + 3600)
    rw = rlog.meta["runway"]
    best = {}
    for f in rlog.frames:
        ac = f["ac"]
        for i in range(len(ac)):
            for j in range(i + 1, len(ac)):
                a, b = ac[i], ac[j]
                if abs(a["alt"] - b["alt"]) >= 900:
                    continue
                hd = math.hypot(a["x"] - b["x"], a["y"] - b["y"])
                if hd > 4.5 or scoring._near_runway(a, airport, rw) or scoring._near_runway(b, airport, rw):
                    continue
                r = hd / scoring._minimum_nm(a, b, airport, rw)
                p = tuple(sorted((a["cs"], b["cs"])))
                if r < scoring.CLOSE_CALL_RATIO and r < best.get(p, (9,))[0]:
                    fa = airport.runway_frame(rw, a["x"], a["y"]); fb = airport.runway_frame(rw, b["x"], b["y"])
                    best[p] = (r, hd, abs(a["alt"] - b["alt"]), a["alt"], b["alt"], a.get("phase"), b.get("phase"), fa, fb, f["t"])
    for p, v in best.items():
        r, hd, dv, aa, ba, pa, pb, fa, fb, t = v
        print(f"real session {s['id']} {rw} t={t:.0f}s {p[0]}/{p[1]}: {hd:.2f} NM ({r:.2f} of minimum), {dv:.0f} ft apart, "
              f"{aa:.0f}/{ba:.0f} ft, {pa}/{pb}, along {fa[0]:.1f}/{fb[0]:.1f} beside {fa[1]:+.1f}/{fb[1]:+.1f}")
