# Losses of separation between two arrivals in a saved session: which pair, second by second, and what each was told; and the same two aircraft in another flight of the hour.
import json,math,sys
def load(f): s=json.load(open(f)); return s,{x["t"]:{a["cs"]:a for a in x["ac"]} for x in s["frames"]}
s,F=load(sys.argv[1]); hits={}
for t,ac in F.items():
    L=list(ac.values())
    for i,a in enumerate(L):
        for b in L[i+1:]:
            d=math.hypot(a["x"]-b["x"],a["y"]-b["y"])
            if abs(a["alt"]-b["alt"])<900 and d<2.9 and min(a["alt"],b["alt"])>1500: hits.setdefault((a["cs"],b["cs"]),[]).append((t,round(d,2),a["alt"]-b["alt"],a["phase"],b["phase"]))
print({k:(v[0],v[-1],min(q[1] for q in v)) for k,v in hits.items()})
for (a,b),v in hits.items():
    if min(q[1] for q in v)>=2.45 and "final" in str(v[0][3:]): continue
    t0=v[0][0]
    for t in sorted(F):
        if t0-200<=t<=v[-1][0]+12 and (t%20==0 or abs(t-t0)<=8) and a in F[t] and b in F[t]:
            p,q=F[t][a],F[t][b]; print("  ",t,a,(round(p["x"],1),round(p["y"],1)),p["alt"],p["vs"],p["hdg"],"|",b,(round(q["x"],1),round(q["y"],1)),q["alt"],q["vs"],q["hdg"],"|",round(math.hypot(p["x"]-q["x"],p["y"]-q["y"]),2),"NM",p["alt"]-q["alt"],"ft")
    for c in (a,b): print("  ",c,[(e["t"],e["kind"][:5],e["text"].replace(c+", ","")[:110]) for e in s["events"] if e.get("cs")==c and t0-260<=e["t"]<=v[-1][0]+20])
