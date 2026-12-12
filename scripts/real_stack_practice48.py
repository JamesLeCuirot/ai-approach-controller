"""The real controllers' stack exits on the 48 practice hours (seed 2028), counted as scripts/real_stack_order.py does,
for a like-for-like comparison with the network's flights of the same hours. PYTHONPATH=. python ..."""
import sys
from datetime import date, datetime, timezone
sys.path.insert(0, "scripts")
from approach.ai import pupil as P
from approach.data.arrivals import load_day
import importlib.util
spec = importlib.util.spec_from_file_location("rso", "scripts/real_stack_order.py")
src = open("scripts/real_stack_order.py").read().split("days = sorted")[0]
ns = {}
exec(compile(src, "real_stack_order_head", "exec"), ns)
count = ns["count"]
S = P.sessions_of(P.PRACTICE_SEED, 48, 0, 3)
tot = [0, 0, 0]
for n, s in enumerate(S):
    d, h = s["hour"]
    start = datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp() + h * 3600 + s["offset_s"]
    c = count(load_day(date.fromisoformat(d), "EGKK")["arrivals"], (start, start + 3600))
    tot = [x + y for x, y in zip(tot, c)]
print(f"real controllers, 48 practice hours: {tot[0]} exits, {tot[1]} out of turn ({100*tot[1]/max(tot[0],1):.1f}%), {tot[2]} from above")
