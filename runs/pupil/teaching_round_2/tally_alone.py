"""Alone flights side by side: python tally_alone.py <dir> <arm> <tag> [tag ...]"""
import csv, glob, re, sys
d, arm, tags = sys.argv[1], sys.argv[2], sys.argv[3:]
extra = {"emergency": ["emergency_minutes", "emergency_overtaken"], "closed": ["closed_go_arounds"], "storms": ["storm_entries", "weather_deviations"],
         "change": ["went_around_at_the_closed_runway", "minutes_with_no_landing"], "rate": [], "practice": []}[arm]
for tag in tags:
    files = sorted(glob.glob(f"{d}/{tag}_s*_{arm}.csv") + glob.glob(f"{d}/{tag}_session_*_{arm}.csv"), key=lambda f: int(re.search(r"_s(?:ession_)?(\d+)_", f).group(1)))
    tot = {"l": 0, "g": 0, "gaps": 0, "landed": 0, "arr": 0, "min": 0.0}
    more = {k: [] for k in extra}
    per = []
    for f in files:
        r = list(csv.DictReader(open(f)))[0]
        tot["l"] += int(r["separation_losses"]); tot["g"] += int(r["go_arounds"]); tot["gaps"] += int(r["gaps_inside_minimum"])
        tot["landed"] += int(r["landed"]); tot["arr"] += int(r["arrivals"]); tot["min"] += float(r["minutes_per_arrival_all"]) * int(r["arrivals"])
        for k in extra:
            if r.get(k) not in (None, ""):
                more[k].append(float(r[k]))
        per.append(f"{r['session']}:{r['landed']}/{r['arrivals']},{r['separation_losses']}l" + "".join(f",{r.get(k, '')}" for k in extra))
    if files:
        print(f"{tag:8} {arm:9} {len(files)} sessions: {tot['landed']}/{tot['arr']} landed, {tot['l']} losses, {tot['g']} go-arounds, {tot['gaps']} gaps, {tot['min'] / max(tot['arr'], 1):.2f} min"
              + "".join(f"; {k} mean {sum(v) / len(v):.1f} sum {sum(v):.0f}" for k, v in more.items() if v) + " | " + " ".join(per))
