"""Trace each loss of separation of a kept flight (scripts/keep_flight.py): what the two aircraft were told and where
they were over the minutes before it.   python scripts/trace_loss.py <KEEP> [minutes before, default 4]"""
import json
import math
import sys

stem, before = sys.argv[1], (float(sys.argv[2]) if len(sys.argv) > 2 else 4.0) * 60
events = [json.loads(line) for line in open(stem + ".events.jsonl")]
pos = {}
for line in open(stem + ".pos.jsonl"):
    r = json.loads(line)
    pos[r.pop("t")] = r
losses = [e for e in events if e["kind"] == "separation_loss"]
print(f"{len(losses)} losses of separation; to t = {max(pos)}")
for e in losses:
    words = e["text"].replace(",", "").split()
    a, b = words[2], words[4]
    print(f"\n== t {e['t']:.0f}: {e['text']}")
    for t in sorted(pos):
        if e["t"] - before <= t <= e["t"] + 15 and t % 10 == 0 and a in pos[t] and b in pos[t]:
            p, q = pos[t][a], pos[t][b]
            d = math.hypot(p[12] - q[12], p[13] - q[13])
            show = lambda cs, v: f"{cs} {v[2]:>5} ft {v[3]:>6} fpm {v[4]:>3} kt hdg {v[5]:>3} {v[6]} {v[8] or v[14] or '':5} told {v[10]:>5}{' exp' if v[11] else ''}"  # noqa: E731
            print(f"  {t:>5}  {show(a, p)} | {show(b, q)} | {d:4.1f} NM {abs(p[2] - q[2]):>5} ft")
    for x in events:
        if e["t"] - before - 60 <= x["t"] <= e["t"] + 15 and x.get("cs") in (a, b) and x["kind"] in (
                "instruction", "blocked", "takeover", "separation_loss", "go_around"):
            print(f"    {x['t']:>6.0f} {x['kind']:12} {x['text'][:150]}")
