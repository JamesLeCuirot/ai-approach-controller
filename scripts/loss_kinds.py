"""Sort the losses of separation in kept flights (keep_flight_deps) by kind.
python loss_kinds.py <stem>...   (stem: .../s, with s.events.jsonl, s.pos.jsonl)"""
import json, math, sys

STACKS = {"WILLO": None, "TIMBA": None}
for stem in sys.argv[1:]:
    ev = [json.loads(l) for l in open(stem + ".events.jsonl")]
    rows = [json.loads(l) for l in open(stem + ".pos.jsonl")]
    pos = {(r["_part"], r["t"]): r for r in rows}
    change_at = max((r["t"] for r in rows if r["_part"] == 1), default=None)
    for e in ev:
        if e["kind"] != "separation_loss":
            continue
        w = e["text"].replace(",", "").split(); a, b = w[2], w[4]
        t = int(e["t"] // 10 * 10)
        r = pos.get((e["part"], t)) or pos.get((e["part"], t - 10)) or {}
        A, B = r.get(a), r.get(b)
        if not A or not B:
            print(stem.split("/")[-2], e["part"], round(e["t"]), "?", e["text"][-25:]); continue
        def kind(v):
            return v[6] + ("@" + v[8] if v[8] else "")
        up = [v for v in (A, B) if v[3] > 300]; down = [v for v in (A, B) if v[3] < -300]
        level = [v for v in (A, B) if abs(v[3]) <= 300]
        if len(down) == 1 and len(level) == 1:
            shape = "descent onto a level one"
        elif len(down) == 2:
            shape = "both descending"
        elif len(up) == 1 and level:
            shape = "climb into a level one"
        elif up and down:
            shape = "one climbing, one descending"
        else:
            shape = "level, converging"
        after = "" if e["part"] == 1 else f"{e['t'] / 60:.0f} min after the change"
        print(f"{stem.split('/')[-2]:4} part {e['part']} t {round(e['t']):5} {after:28} | {a} {kind(A):12} {A[2]:>5}ft {A[3]:+5} | "
              f"{b} {kind(B):12} {B[2]:>5}ft {B[3]:+5} | {shape} | {e['text'].split(': ')[1].split(', ', 1)[-1] if ', ' in e['text'] else ''}")
