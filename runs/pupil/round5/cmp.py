# Arms of where5.py side by side on the hours all of them flew; the difference from the first arm hour by hour with its t.
import json,glob,os,sys,math
R="/tmp/claude-0/s/673045013810/scratchpad/r3/"; arms=sys.argv[1:]
D={a:{int(os.path.basename(f)[:-5]):json.load(open(f)) for f in glob.glob(f"{R}{a}/[0-9]*.json")} for a in arms}
H=sorted(set.intersection(*(set(d) for d in D.values()))); K=["arrivals","landed","separation_losses","losses_with_departures","losses_with_others","close_calls","go_arounds","gaps_inside_minimum"]
def total(r): return sum(float(r.get(k) or 0) for k in ("separation_losses","losses_with_departures","losses_with_others"))
print(len(H),"hours")
for a in arms:
    r=[D[a][h]["row"] for h in H]; n=sum(float(x["arrivals"]) for x in r)
    print(f"{a:12}",{k:int(sum(float(x.get(k) or 0) for x in r)) for k in K},"every loss",int(sum(map(total,r))),"min",round(sum(float(x["minutes_per_arrival_all"])*float(x["arrivals"]) for x in r)/n,2),"instr",round(sum(float(x.get("pupil_instructions") or x.get("instructions") or 0) for x in r)/n,1))
def t(d):
    m=sum(d)/len(d); v=sum((x-m)**2 for x in d)/(len(d)-1); return m*len(d),(m/math.sqrt(v/len(d)) if v else 0.0)
for a in arms[1:]:
    print(a,"less",arms[0],{k:"%+.0f (t %.1f)"%t([float(D[a][h]["row"].get(k) or 0)-float(D[arms[0]][h]["row"].get(k) or 0) for h in H]) for k in K[2:]},"every loss %+.0f (t %.1f)"%t([total(D[a][h]["row"])-total(D[arms[0]][h]["row"]) for h in H]),
          "minutes %+.2f (t %.1f)"%((lambda q:(q[0]/len(H),q[1]))(t([float(D[a][h]["row"]["minutes_per_arrival_all"])-float(D[arms[0]][h]["row"]["minutes_per_arrival_all"]) for h in H]))),"hours that differ",sum(D[a][h]["pos"]!=D[arms[0]][h]["pos"] for h in H))
