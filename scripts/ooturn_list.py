"""List the real-like out-of-turn stack exits in kept flights: for each, the leaver and the earlier holder still
there, when each began to hold, their levels then and at the exit, and the leaver's level history on its way in.
python ooturn_list.py <stem>..."""
import json, sys

def hd(a, b):
    return (b - a + 180.0) % 360.0 - 180.0

for stem in sys.argv[1:]:
    rows = [json.loads(l) for l in open(stem + ".pos.jsonl")]
    for part in sorted({r["_part"] for r in rows}):
        R = [x for x in rows if x["_part"] == part]
        start, turned, last_hdg, prev, startalt = {}, {}, {}, {}, {}
        hist = {}
        for r in R:
            now = {}
            for cs, v in r.items():
                if cs.startswith("_") or cs == "t":
                    continue
                hist.setdefault(cs, []).append((r["t"], v[2], v[6], v[8]))
                if v[6] == "hold" and v[8] and v[9] != "to_fix":
                    now[cs] = (v[8], v[2])
                    key = (cs, v[8])
                    if key not in start:
                        start[key] = r["t"]; startalt[key] = v[2]
                    if key in last_hdg:
                        turned[key] = turned.get(key, 0.0) + abs(hd(last_hdg[key], v[5]))
                    last_hdg[key] = v[5]
            for cs, (fix, alt) in prev.items():
                if now.get(cs, (None,))[0] == fix or cs not in r:
                    continue
                key = (cs, fix)
                if turned.get(key, 0) < 300:
                    continue
                for o, (ofix, oalt) in now.items():
                    if ofix != fix or o == cs:
                        continue
                    ok = (o, fix)
                    if start.get(ok, 1e9) < start[key] and turned.get(ok, 0) >= 300:
                        # how the leaver came down on its way in: its level 5 and 2 minutes before it began to hold
                        h = [x for x in hist[cs] if x[0] <= start[key]]
                        lv = lambda dt: next((x[1] for x in reversed(h) if x[0] <= start[key] - dt), None)
                        ho = [x for x in hist[o] if x[0] <= start[key]]
                        print(f"{stem.split('/')[-1]} p{part} {fix:6} t={r['t']:6.0f} leaver {cs:8} held from {start[key]:5.0f} "
                              f"at {startalt[key]:5.0f} (gap {start[key]-start[ok]:4.0f} s) | earlier {o:8} from "
                              f"{start[ok]:5.0f} at {startalt[ok]:5.0f}, now {oalt:5.0f}; when leaver began: {ho[-1][1] if ho else None}")
            prev = now
