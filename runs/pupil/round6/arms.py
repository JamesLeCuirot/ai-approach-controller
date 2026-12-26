# Arms of gate.py side by side on the hours all have flown: totals, the difference from the first with its t, and each loss with traffic.
import json,glob,os,math,sys
G="/tmp/claude-0/s/673045013810/scratchpad/r3/gated/"; arms=sys.argv[1:]; D={a:{int(os.path.basename(f)[:-5]):json.load(open(f)) for f in glob.glob(G+a+"/plain/*.json")} for a in arms}
H=sorted(set.intersection(*(set(d) for d in D.values()))); v=lambda r,k: float(r.get(k) or 0); K=("separation_losses","losses_with_departures","losses_with_others","close_calls","go_arounds","gaps_inside_minimum")
print(len(H),"hours")
for a in arms:
    r=[D[a][h] for h in H]; n=sum(v(x,"arrivals") for x in r); print(f"{a:12} landed {int(sum(v(x,'landed') for x in r))} of {int(n)}",{k:int(sum(v(x,k) for x in r)) for k in K},"min",round(sum(v(x,"minutes_per_arrival_all")*v(x,"arrivals") for x in r)/n,2),"guided",int(sum(v(x,"guided") for x in r)),"stepped in",int(sum(v(x,"stepped_in") for x in r)))
def t(d): m=sum(d)/len(d); s=math.sqrt(sum((x-m)**2 for x in d)/max(len(d)-1,1)); return f"{sum(d):+.0f} (t {m/(s/math.sqrt(len(d))) if s else 0:.1f})"
for a in arms[1:]: print(a,"less",arms[0],{k:t([v(D[a][h],k)-v(D[arms[0]][h],k) for h in H]) for k in K},"minutes %+.2f"%(sum(v(D[a][h],"minutes_per_arrival_all")-v(D[arms[0]][h],"minutes_per_arrival_all") for h in H)/len(H)))
for a in arms[1:]:
    for h in H:
        for L in D[a][h].get("traffic_losses") or []: print(a,"hour",h,"t",L["t"],L["arrival"],"with",L["kind"],L["other"],[(w["before"],w["arrival"],w["other"]) for w in L["way"] if w["before"] in (90,0)])
