"""The recorded live hours flown again (fly.sh), set beside the real controllers: python runs/shadow/flown_again/tally.py

For each way flown (as_it_stands, three_options, ...), over the aircraft that landed in it and that the real
controllers also landed in the hour (each hour's compare.json): minutes per arrival from handover to touchdown, by
runway, hour by hour against the real controllers, and how many aircraft were quicker than with them. Only hours
flown every way named are counted, so the columns are like for like."""
import json
import sys
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
SHADOW = HERE.parent
ways = sys.argv[1:] or ["as_it_stands", "three_options"]
hours = sorted(p.name for p in SHADOW.iterdir() if (p / "compare.json").is_file())
rows = []
for h in hours:
    flown = {w: HERE / f"{h}_{w}.json" for w in ways}
    if not all(p.is_file() for p in flown.values()):
        continue
    flown = {w: json.loads(p.read_text()) for w, p in flown.items()}
    compare = json.loads((SHADOW / h / "compare.json").read_text())
    real = {a["callsign"]: a["real_minutes"] for a in compare["aircraft"] if a.get("real_minutes") is not None}
    both = sorted(cs for cs in real if all(cs in f["aircraft"] for f in flown.values()))
    rows.append({"hour": h, "runway": compare["runway"], "both": both, "real": [real[cs] for cs in both],
                 **{w: [flown[w]["aircraft"][cs] for cs in both] for w in ways},
                 "counts": {w: (flown[w]["landed"], flown[w]["handed_over"], flown[w]["separation_losses"],
                                flown[w]["go_arounds"], flown[w]["gaps_inside_minimum"]) for w in ways}})
if not rows:
    sys.exit("no hour has been flown every way named yet")
print(f"{len(rows)} hours flown every way; {sum(len(r['both']) for r in rows)} aircraft the real controllers also landed")
print(f"{'hour':16} rwy  n   real  " + "  ".join(f"{w:>22}" for w in ways))
for r in rows:
    cells = [f"{mean(r[w]):6.2f} ({mean(r[w]) - mean(r['real']):+5.2f}) {'/'.join(map(str, r['counts'][w][2:]))}" if r["both"]
             else f"{'':>22}" for w in ways]
    print(f"{r['hour']:16} {r['runway']} {len(r['both']):>2} {mean(r['real']) if r['both'] else 0:6.2f}  " + "  ".join(f"{c:>22}" for c in cells))


def line(name, pick):
    sel = [r for r in rows if pick(r) and r["both"]]
    if not sel:
        return
    allr = [m for r in sel for m in r["real"]]
    cells = [f"{mean([m for r in sel for m in r[w]]):6.2f}" for w in ways]
    print(f"{name:24} {len(allr):>3} aircraft  real {mean(allr):6.2f}  " + "  ".join(f"{w} {c}" for w, c in zip(ways, cells)))


line("all", lambda r: True)
line("08R", lambda r: r["runway"].startswith("08"))
line("26L", lambda r: r["runway"].startswith("26"))
for w in ways:
    diffs = [mean(r[w]) - mean(r["real"]) for r in rows if r["both"]]
    quicker = sum(1 for r in rows for a, b in zip(r[w], r["real"]) if a < b)
    landed = sum(r["counts"][w][0] for r in rows), sum(r["counts"][w][1] for r in rows)
    trouble = [sum(r["counts"][w][k] for r in rows) for k in (2, 3, 4)]
    print(f"{w}: landed {landed[0]} of {landed[1]}; losses of separation {trouble[0]}, go-arounds {trouble[1]}, gaps inside the "
          f"minimum {trouble[2]}; the middle hour {median(diffs):+.2f} min against the real controllers; hours quicker than "
          f"them {sum(1 for d in diffs if d < 0)} of {len(diffs)}; aircraft quicker than with them {quicker}")
if len(ways) > 1:
    a, b = ways[0], ways[-1]
    d = [mean(r[b]) - mean(r[a]) for r in rows if r["both"]]
    print(f"{b} against {a}: quicker in {sum(1 for x in d if x < -0.005)} hours, slower in {sum(1 for x in d if x > 0.005)}, "
          f"by {min(d):+.2f} to {max(d):+.2f} min per arrival")
