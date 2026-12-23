"""The surprises three ways: today's standard with foresight, without foresight and without the guide, and the proposed; the hours all three have flown."""
import json,glob,os,math
R="/tmp/claude-0/s/673045013810/scratchpad/r3/gated/"; A=("now","blind","prop"); P=[]
for s in ("closed","rate","emergency","storms","change"):
    k="change" if s=="change" else "plain"
    for f in sorted(glob.glob(f"{R}sur_blind_{s}/{k}/*.json")): P.append((s,os.path.basename(f)[:-5],*[json.load(open(f.replace("sur_blind_",f"sur_{a}_"))) for a in A]))
L=lambda d: sum(d.get(q) or 0 for q in ("separation_losses","losses_with_departures","losses_with_others")); print(len(P),"hours",sum(p[2]["arrivals"] for p in P),"arrivals: foresight / none, no guide / none, guide (proposed)")
def t(g,i,Q):
    d=[g(p[4])-g(p[i]) for p in Q]; m=sum(d)/len(d); v=math.sqrt(sum((x-m)**2 for x in d)/max(len(d)-1,1)/len(d)); return f"{m:+.2f}, t {m/v if v else 0:+.1f}"
M=lambda d:d["minutes_per_arrival_all"]
for n,g in (("losses",L),("  with traffic",lambda d:L(d)-d["separation_losses"]),("close calls",lambda d:d["close_calls"]),("go-arounds",lambda d:d["go_arounds"]),("pairs too close",lambda d:d["gaps_inside_minimum"]),("departures held",lambda d:d.get("departures_held") or 0),("not landed",lambda d:d["arrivals"]-d["landed"]),("minutes",M)):
    print(f"{n:16}",[round(sum(g(p[i]) for p in P)/(len(P) if n=="minutes" else 1),2) for i in (2,3,4)],"  proposed less no guide",t(g,3,P),"  less foresight",t(g,2,P))
for s in ("closed","rate","emergency","storms","change"):
    Q=[p for p in P if p[0]==s]
    if Q: print(f"minutes {s:10} {len(Q)}",[round(sum(M(p[i]) for p in Q)/len(Q),2) for i in (2,3,4)],"losses",[sum(L(p[i]) for p in Q) for i in (2,3,4)],"go-arounds",[sum(p[i]["go_arounds"] for p in Q) for i in (2,3,4)])
