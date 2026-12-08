"""How often the REAL controllers took an aircraft off a stack out of turn (it stopped holding while one that began
to hold at that fix before it was still holding) or from above (while another was holding there more than 300 ft
below it), counted as fly --stack-order counts them, from the real holds (approach.data.arrivals: hold_fix,
hold_t). Over every day held, and over the hours of the eight busiest practice sessions. Stage 4's yardstick for
stacks emptied in order (8 December 2026: 5.9% out of turn and 1.2% from above over 7,213 real exits; on the eight
busiest hours 4 of 58 out of turn and none from above).   PYTHONPATH=. python scripts/real_stack_order.py"""
import glob
from collections import defaultdict
from datetime import date, datetime, timezone
from approach.ai import pupil as P
from approach.data.arrivals import load_day
from approach.data import other_traffic as O


def alt_at(a, t):
    pts = [(p[0], float(p[3])) for p in a["track"] if isinstance(p[3], (int, float))]
    best = min(pts, key=lambda p: abs(p[0] - t), default=None)
    return best[1] if best and abs(best[0] - t) < 30 else None


def count(arrivals, window=None):
    exits = out = above = 0
    by_fix = defaultdict(list)
    for a in arrivals:
        if a.get("hold_fix") and a.get("hold_t"):
            by_fix[a["hold_fix"]].append(a)
    for fix, hs in by_fix.items():
        for a in hs:
            s, e = a["hold_t"]
            if window and not (window[0] <= e < window[1]):
                continue
            exits += 1
            others = [b for b in hs if b is not a and b["hold_t"][0] <= e < b["hold_t"][1]]
            if any(b["hold_t"][0] < s for b in others):
                out += 1
            me = alt_at(a, e)
            if me is not None and any((x := alt_at(b, e)) is not None and x < me - 300 for b in others):
                above += 1
    return exits, out, above


days = sorted({p.split("/")[-1][:10] for p in glob.glob("data/real/egkk/arrivals/*.json*")})
tot = [0, 0, 0]
for d in days:
    try:
        arr = load_day(date.fromisoformat(d), "EGKK")["arrivals"]
    except Exception:
        continue
    c = count(arr)
    tot = [x + y for x, y in zip(tot, c)]
print(f"every day held ({len(days)}): {tot[0]} exits from a stack, {tot[1]} out of turn ({100*tot[1]/max(tot[0],1):.1f}%), "
      f"{tot[2]} from above ({100*tot[2]/max(tot[0],1):.1f}%)")
S = P.sessions_of(P.PRACTICE_SEED, 48, 0, 3)
b = [0, 0, 0]
for n in (35, 17, 6, 7, 10, 20, 28, 24):
    d, h = S[n]["hour"]
    start = datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp() + h * 3600 + S[n]["offset_s"]
    c = count(load_day(date.fromisoformat(d), "EGKK")["arrivals"], (start, start + 3600))
    b = [x + y for x, y in zip(b, c)]
    print(n, c)
print(f"eight busiest practice hours: {b[0]} exits, {b[1]} out of turn, {b[2]} from above")
