"""For each loss of separation in a kept flight: the two aircraft's instructions and refusals in the 3 minutes before,
and their states every 20 s from 2 minutes before. python loss_story.py <stem> [--brief]"""
import json, math, sys
stem = sys.argv[1]; brief = "--brief" in sys.argv
ev = [json.loads(l) for l in open(stem + ".events.jsonl")]
rows = [json.loads(l) for l in open(stem + ".pos.jsonl")]
pos = {(r["_part"], r["t"]): r for r in rows}
for e in ev:
    if e["kind"] != "separation_loss":
        continue
    w = e["text"].replace(",", "").split(); a, b = w[2], w[4]
    print(f"=== part {e['part']} t {round(e['t'])}: {e['text']}")
    for x in ev:
        if x["part"] == e["part"] and e["t"] - 180 <= x["t"] <= e["t"] and x["kind"] in ("instruction", "blocked", "takeover", "teacher") \
                and (a in x["text"] or b in x["text"]):
            print(f"   {round(x['t']):5} {x['kind']:11} {x['text'][:150]}")
    if brief:
        continue
    t0 = int(e["t"] // 10 * 10)
    for t in range(t0 - 120, t0 + 11, 20):
        r = pos.get((e["part"], t))
        if not r or a not in r or b not in r:
            continue
        A, B = r[a], r[b]
        print(f"   t{t:5}  {a} {A[6]:5} {A[2]:5.0f}ft {A[3]:+5.0f} {A[4]:3.0f}kt hdg{A[5]:3.0f} | {b} {B[6]:5} {B[2]:5.0f}ft {B[3]:+5.0f} {B[4]:3.0f}kt hdg{B[5]:3.0f} | {math.hypot(A[0]-B[0], A[1]-B[1]):.1f} NM")
