"""The real controllers on the 120 test hours, by the wake categories as they were and as EASA has them: their benchmark row (which should not move) and the pairs landing inside the distance minima. real_wake.py <part 0-3>"""
import json, os, sys
from datetime import date, datetime, timezone
from approach import wake
from approach.airports import egkk
from approach.benchmark import test_sessions
from approach.data.arrivals import load_day
from approach.data.real_sessions import real_session
A = egkk.load(); D = {}; out = []; part = int(sys.argv[1])
for s in test_sessions()[part::4]:
    d, h = s["hour"]; D.setdefault(d, None)
    if D[d] is None: D[d] = load_day(date.fromisoformat(d), "EGKK")
    t = datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp() + h * 3600 + s["offset_s"]; r = {"session": s["id"], "scheme": wake.scheme_for(d)}
    for on in "01":
        os.environ["APPROACH_WAKE_OFFICIAL"] = on; L = real_session(D[d], A, t, t + 3600); r[on] = {k: L.scores.get(k, 0) for k in ("landed", "separation_losses", "close_calls", "wake_violations", "minutes_per_arrival")}
    out.append(r)
json.dump(out, open(f"/tmp/claude-0/s/673045013810/scratchpad/r6/real_wake_{part}.json", "w"))
