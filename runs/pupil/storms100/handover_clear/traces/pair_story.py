"""The story of each loss of separation in a kept storm flight: both aircraft every 10 s for the 2.5 minutes before,
their distance and height gap, the nearest cell's edge, and what each was told or refused (with the reason).
python pair_story.py <stem>   (stem with .events.jsonl, .pos.jsonl, .cells.json, .deploss.jsonl)"""
import json, math, sys
sys.path.insert(0, "/home/user/aac-hcstd-fly")
from approach.sim.storms import cell_at

s = sys.argv[1]
ev = [json.loads(l) for l in open(s + ".events.jsonl")]
rows = {(r["_part"], r["t"]): r for r in map(json.loads, open(s + ".pos.jsonl"))}
try:
    cells = json.load(open(s + ".cells.json"))
except Exception:
    cells = []


def edge(v, t):
    ds = [math.hypot(v[12] - a[0], v[13] - a[1]) - a[2] for a in (cell_at(c, t) for c in cells) if a]
    return min(ds) if ds else None


def story(part, t0, a, b, kind):
    print(f"\n=== {kind} part {part} t {t0}: {a} / {b}")
    for t in range(int(t0 // 10 * 10) - 150, int(t0) + 15, 10):
        r = rows.get((part, t))
        if not r:
            continue
        A, B = r.get(a), r.get(b)
        if A is None and b:  # a departure or other traffic
            pass
        line = f"{t:5}"
        for cs, v in ((a, A), (b, B)):
            if v:
                e = edge(v, t)
                line += f" | {cs:8} {v[6]:4} {v[2]:5}ft {v[3]:+5} hdg {v[5]:3} {v[4]:3}kt tgt {v[10]:5} {v[14] or '':5} cell {e if e is None else round(e,1)}"
            else:
                d = [x for x in r["_dep"] + r["_oth"] if x[0] == cs]
                if d:
                    line += f" | {cs:8} dep/oth {d[0][3]:5}ft"
        if A and B:
            line += f" || {math.hypot(A[12]-B[12], A[13]-B[13]):.2f} NM {abs(A[2]-B[2]):4} ft"
        elif A:
            d = [x for x in r["_dep"] + r["_oth"] if x[0] == b]
            if d:
                line += f" || {math.hypot(A[12]-d[0][1], A[13]-d[0][2]):.2f} NM {abs(A[2]-d[0][3]):4} ft"
        print(line)
    for e in ev:
        if e.get("part") == part and t0 - 180 <= e["t"] <= t0 + 10 and e["kind"] in ("instruction", "blocked", "pilot", "takeover", "note") \
                and (a in e.get("text", "") or (b and b in e.get("text", "")) or e.get("cs") in (a, b)):
            print(f"   {e['t']:7.0f} {e['kind']:11} {e.get('text','')[:170]}")


for e in ev:
    if e["kind"] == "separation_loss":
        w = e["text"].replace(",", "").split()
        story(e["part"], e["t"], w[2], w[4], "arrivals")
for l in open(s + ".deploss.jsonl"):
    d = json.loads(l)
    story(d["part"], d["t"], d["arr"], d["dep"], "departure")
