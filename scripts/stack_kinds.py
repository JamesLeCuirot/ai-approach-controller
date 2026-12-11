"""Sort the out-of-turn stack exits in kept flights (keep_flight_deps .pos.jsonl) by kind.
python stack_kinds.py <stem>...   For each fix, an aircraft's hold runs from its first row holding there to its last;
it leaves when its next row is not holding there. Out of turn: another that began to hold there before it is still
holding. Kinds: 'later below' (it began after the earlier one and is lower: the stack built out of order), 'from
above' (it is higher than the earlier one), 'level' (within 300 ft), and whether it held under a minute."""
import json, sys
from collections import Counter

kinds = Counter(); total = Counter(); examples = []
for stem in sys.argv[1:]:
    rows = [json.loads(l) for l in open(stem + ".pos.jsonl")]
    for part in sorted({r["_part"] for r in rows}):
        pr = [r for r in rows if r["_part"] == part]
        start = {}  # (cs, fix) -> first t holding
        prev = {}
        for r in pr:
            now = {}
            for cs, v in r.items():
                if cs.startswith("_") or cs == "t":
                    continue
                if v[6] == "hold" and v[8]:
                    now[cs] = (v[8], v[2])
                    start.setdefault((cs, v[8]), r["t"])
            for cs, (fix, alt) in prev.items():
                if now.get(cs, (None,))[0] == fix:
                    continue
                if cs not in r:  # landed or gone: not an exit from a hold
                    continue
                total["exits"] += 1
                t0 = start.pop((cs, fix), r["t"])
                earlier = [(o, a) for o, (f, a) in now.items() if f == fix and start.get((o, f), 1e9) < t0]
                if not earlier:
                    continue
                total["out of turn"] += 1
                low = min(a for _, a in earlier)
                k = "later below" if alt < low - 300 else ("from above" if alt > low + 300 else "level")
                k += ", held < 1 min" if r["t"] - t0 < 60 else ""
                kinds[k] += 1
                if len(examples) < 12:
                    examples.append(f"{stem.split('/')[-1]} p{part} t{r['t']} {cs} at {fix} {alt}ft held {r['t'] - t0}s; earlier there: "
                                    + ", ".join(f"{o} {a}ft" for o, a in earlier))
            prev = now
print(dict(total)); print(dict(kinds))
for e in examples: print("  ", e)
