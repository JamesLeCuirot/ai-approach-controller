"""The real controllers on the 120 test hours (seed 2026), counted as the simulated world counts losses with traffic
(approach.data.other_traffic.real_losses_with_traffic): an arrival and a departure above 1,500 ft, or other traffic,
within 2.9 NM and 900 ft. A count of closeness from the tracks, which knows nothing of how the two were kept apart
(visual separation, the departure routes, the tower). PYTHONPATH=. python scripts/real_traffic_test_hours.py"""
from datetime import datetime, timezone
from approach.ai import pupil as P
from approach.airports import egkk
from approach.data import other_traffic as O
ap = egkk.load()
S = P.sessions_of(2026, 120, test=True)
tot = {"arrivals": 0, "losses_with_departures": 0, "losses_with_others": 0}
for s in S:
    d, h = s["hour"]
    start = datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp() + h * 3600 + s["offset_s"]
    r = O.real_losses_with_traffic(d, ap, start, start + 3600)
    for k in tot:
        tot[k] += r.get(k, 0)
    if r.get("losses_with_departures") or r.get("losses_with_others"):
        print(s["id"], d, h, {k: r.get(k) for k in tot}, flush=True)
print("TOTAL", tot)
