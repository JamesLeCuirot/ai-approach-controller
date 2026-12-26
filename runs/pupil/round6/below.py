"""The standard's losses with traffic over the 90 hours: how high the arrival was, minute by minute before, against the lowest real arrivals fly there."""
import glob, json, os, sys
from approach.data.arrival_floors import floor_at
G = "/tmp/claude-0/s/673045013810/scratchpad/r3/gated/"; seen = set(); n = b = 0
for f in sorted(glob.glob(G + "wide/plain/*.json")) + sorted(glob.glob(G + "fresh_std_*/*/*.json")):
    r = json.load(open(f))
    for l in r.get("traffic_losses") or []:
        w = l["way"]; e = w[-1]; x, y, alt = e["arrival"][:3]; fl = floor_at("EGKK", r["runway"], x, y)
        pre = [(round(p["arrival"][2] / 100), round(floor_at("EGKK", r["runway"], *p["arrival"][:2]) / 100)) for p in w[::max(len(w) // 5, 1)]]
        n += 1; b += alt < fl - 100
        print(f"{f.split('/')[-3]}/{f.split('/')[-1][:-5]:4} {r['runway']} {l['kind']:9} {l['other']:8} {l['arrival']:8} arrival {alt:.0f} ft, real floor {fl:.0f}  other {e['other'][2]:.0f}  | before (alt/floor FL): {pre}")
print(b, "of", n, "below where real arrivals fly")
if n: print([k for k in w[-1]], len(w), {k: (v if len(str(v)) < 40 else "...") for k, v in l.items() if k != "way"})
