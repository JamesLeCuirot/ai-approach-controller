import json, sys
from approach.data.arrival_floors import floor_at
G="/tmp/claude-0/s/673045013810/scratchpad/r3/gated/"
for a in ("new_std","new_high9"):
    r=json.load(open(f"{G}{a}/plain/{sys.argv[1]}.json")); print(a,"minutes",r["minutes_per_arrival_all"],"held",r["held_stack_exits"],"raised",r.get("levels_raised"))
    for l in (r.get("traffic_losses") or [])[:1]:
        for p in l["way"][::max(len(l["way"])//9,1)]: print("  ",p.get("before"),"s before: arrival",[round(q,1) for q in p["arrival"][:3]],"floor",round(floor_at("EGKK",r["runway"],*p["arrival"][:2])),"other",[round(q,1) for q in p["other"][:3]],"told",p.get("told"))
