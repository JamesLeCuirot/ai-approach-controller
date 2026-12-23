"""How each pair landed close: the smallest landing gaps of the kept hours, the last ten minutes of both, what the guide changed and what the look-ahead set. kept_gaps.py <hour>..."""
import json,sys,os
R="/tmp/claude-0/s/673045013810/scratchpad/r3"
for h in sys.argv[1:]:
    g=f"{R}/gated/keep_levels/plain/{h}.json"; a=json.load(open(g)) if os.path.exists(g) else {}; b=json.load(open(f"{R}/gated/guide_levels/plain/{h}.json")); P={}; G=[]; L=[]
    for line in open(f"{R}/kept/{h}.jsonl"):
        r=json.loads(line)
        if "pos" in r:
            for cs,v in r["pos"].items(): P.setdefault(cs,[]).append((r["t"],*v))
        else: (G if "guide" in r else L).append(r)
    land=sorted((p[-1][0],cs) for cs,p in P.items() if p[-1][3]<900 and abs(p[-1][1])<2); pairs=[]
    for (ta,x),(tb,y) in zip(land,land[1:]):
        q=next((z for z in P[y] if abs(z[0]-ta)<=5),None)
        if q: pairs.append((round(q[1]-P[x][-1][1],2),ta,x,y))
    pairs.sort(); print("hour",h,"same as before",all(a.get(k)==b.get(k) for k in ("landed","minutes_per_arrival_all","close_calls","gaps_inside_minimum","guided")),"inside",a.get("gaps_inside_minimum"),"smallest gaps",[(p[0],p[2],p[3]) for p in pairs[:4]])
    for gap,ta,x,y in pairs[:1]:
        for t in range(int(ta)-540,int(ta)+1,45):
            p=next((z for z in P[x] if abs(z[0]-t)<=5),None); q=next((z for z in P[y] if abs(z[0]-t)<=5),None)
            f=lambda z: f"({z[1]:.1f},{z[2]:.1f}) {z[3]} ft {z[4]} kt {'loc' if z[8] else 'clr' if z[7] else z[6]} told {z[9]} {z[10]} {z[11]}" if z else "-"
            print(f"  {t-int(ta):5} {x} {f(p)} | {y} {f(q)}")
        w=lambda R_,k: [(r["t"]-int(ta),r[k],*( (r["along"],r["lateral"],r["want"],r["now"]) if k=="guide" else (r["kind"],r["answer"],r["until"]-r["t"]))) for r in R_ if r[k] in (x,y) and ta-720<r["t"]<ta]
        print("   guide:",w(G,"guide")[-14:]); print("   look:",w(L,"look")[-12:])
