"""One kept surprise hour with the guide beside the same without: each arrival's minutes, holding, landing place, and what the guide did to it. kept_two.py <surprise> <hour>"""
import json,sys,collections
R="/tmp/claude-0/s/673045013810/scratchpad/r3"; s,h=sys.argv[1:3]; X={}
for a in ("blind","prop"):
    r=json.load(open(f"{R}/gated/keepsur_{a}_{s}/plain/{h}.json")); w=json.load(open(f"{R}/gated/sur_{a}_{s}/plain/{h}.json")); P={}; G=[]; L=[]
    for line in open(f"{R}/kept_sur/{a}_{s}_{h}.jsonl"):
        o=json.loads(line)
        if "pos" in o:
            for c,v in o["pos"].items(): P.setdefault(c,[]).append((o["t"],*v))
        else: (G if "guide" in o else L).append(o)
    X[a]=(P,G,L); print(a,"same as the first flight:",all(r.get(k)==w.get(k) for k in ("landed","minutes_per_arrival_all","go_arounds","guided")),{k:r.get(k) for k in ("minutes_per_arrival_all","go_arounds","stack_exits","held_stack_exits","guided","changes_tried_and_made")})
for a in X:
    P,G,L=X[a]; land=sorted((p[-1][0],c) for c,p in P.items()); print(a,"landings by 5 min:",dict(sorted(collections.Counter(int(t//300)*5 for t,_ in land).items())))
P0,P1=X["blind"][0],X["prop"][0]; G=X["prop"][1]; hold=lambda p: sum(1 for x in p if x[6]=="hold")/6; o0=[c for _,c in sorted((p[-1][0],c) for c,p in P0.items())]; o1=[c for _,c in sorted((p[-1][0],c) for c,p in P1.items())]; tot=0
g=collections.defaultdict(lambda:collections.Counter())
seen=set()
for r in G:
    if (r["guide"],r["t"]) in seen: continue
    seen.add((r["guide"],r["t"])); w,n=r["want"],r["now"]; k=("up" if n[2]>w[2] else "down" if n[2]<w[2] else "")+("turn" if (n[0],n[1])!=(w[0],w[1]) else ""); g[r["guide"]][k+(" from hold/direct" if w[0] in (2,3,4,5) or (w[0]==0 and r["told"][0] in (2,3,4,5)) else "")]+=1
for c in sorted(P0,key=lambda c:P0[c][0][0]):
    if c not in P1: continue
    m0,m1=[(p[-1][0]-p[0][0])/60 for p in (P0[c],P1[c])]; tot+=m1-m0
    print(f"{c:9} in {P0[c][0][0]:5} minutes {m0:5.1f} {m1:5.1f} ({m1-m0:+5.1f}) holding {hold(P0[c]):4.1f} {hold(P1[c]):4.1f} landed {o0.index(c)+1:2} {o1.index(c)+1:2}  {dict(g[c])}")
print("extra minutes in all",round(tot,1))
