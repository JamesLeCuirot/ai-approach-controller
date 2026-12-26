"""For each loss of the standard with traffic (90 hours, and the new ones): the highest real floor the arrival was more than 300 ft under in the time kept before it, and when."""
import glob, json
from approach.data.arrival_floors import floor_at
G = "/tmp/claude-0/s/673045013810/scratchpad/r3/gated/"
for f in sorted(glob.glob(G + "wide/plain/*.json")) + sorted(glob.glob(G + "fresh_std_*/*/*.json")) + sorted(glob.glob(G + "new_std/plain/*.json")):
    r = json.load(open(f))
    for l in r.get("traffic_losses") or []:
        w = l["way"]; rw = r["runway"].split()[-1]; un = [(round(floor_at("EGKK", rw, *p["arrival"][:2])), round(p["arrival"][2]), round(p["before"] if "before" in p else 0)) for p in w]
        u = [q for q in un if q[1] < q[0] - 300]; e = w[-1]["arrival"]
        print(f"{f.split('/')[-3]:18} {f.split('/')[-1][:-5]:4} {r['runway']:14} {l['arrival']:8} loss at {e[2]:.0f} ft; under a floor at {len(u)}/{len(un)} of the points kept", ("highest floor %d (flying %d, %s s before)" % max(u) if u else ""), "all floors under:", sorted({q[0] // 500 * 500 for q in u}))
