import json, sys, math
from collections import defaultdict
K=[json.loads(l) for l in open("/tmp/claude-0/s/673045013810/scratchpad/r3/kept/"+sys.argv[1]+".jsonl")]
P=[k for k in K if "pos" in k]; print(len(P),"frames", P[0]["pos"] and list(P[0]["pos"].items())[:1])
first={}; last={}; hold=defaultdict(list); land={}
for f in P:
    for cs,p in f["pos"].items():
        first.setdefault(cs,(f["t"],p)); last[cs]=(f["t"],p)
        if p[5]=="hold": hold[cs].append(f["t"])
for cs,(t,p) in sorted(first.items(), key=lambda x:x[1][0]):
    e=last[cs]; h=hold[cs]
    print(f"{cs:8} in {t/60:5.1f} at along {p[0]:6.1f} lat {p[1]:6.1f} FL{p[2]/100:.0f}  out {e[0]/60:5.1f}  {(e[0]-t)/60:5.1f} min  holding {len(h)/6:4.1f} min from {h[0]/60 if h else 0:.1f}")
