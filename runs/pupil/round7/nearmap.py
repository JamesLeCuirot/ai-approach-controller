import json, glob, os, sys, math
from collections import Counter
S="/tmp/claude-0/s/673045013810/scratchpad/"; arm=sys.argv[1] if len(sys.argv)>1 else "near_std"
A={int(os.path.basename(f)[:-5]):json.load(open(f)) for f in glob.glob(f"{S}r3/{arm}/[0-9]*.json")}; Q={int(k):v for k,v in json.load(open(S+"r6/near_real.json")).items()}
G={int(os.path.basename(f)[:-5]):json.load(open(f)) for f in glob.glob(f"{S}r3/gated/new_std/plain/*.json")}
H=sorted(set(A)&set(Q)); HG=[h for h in H if h in G]; B=(2.9,3.3,3.6,4.0,4.5)
def cnt(rows,b): return sum(1 for n in rows if n[3]<b)
print(len(H),"hours: network alone",{b:sum(cnt(A[h]["near"],b) for h in H) for b in B},"real",{b:sum(cnt(Q[h]["near"],b) for h in H) for b in B})
print(len(HG),"of them with the look-ahead:",{b:int(sum(float(G[h][k]) for h in HG)) for b,k in zip(B[1:],("close_traffic","close_traffic_120","close_traffic_133","close_traffic_150"))},"alone",{b:sum(cnt(A[h]["near"],b) for h in HG) for b in B[1:]},"real",{b:sum(cnt(Q[h]["near"],b) for h in HG) for b in B[1:]})
O=[(h,A[h]["row"]["runway"],*n) for h in H for n in A[h]["near"]]; Rr=[(h,A[h]["row"]["runway"],*n) for h in H for n in Q[h]["near"]]
def where(p):
    x,y=p[0],p[1]; return ("N" if y>5 else "S" if y<-5 else "")+("W" if x<-5 else "E" if x>5 else "")or"over"
for name,f in (("kind",lambda r:r[2]),("runway",lambda r:r[1]),("place",lambda r:r[1]+" "+where(r[7])),("height",lambda r:f"{int(r[7][2]//2000)*2:02}-{int(r[7][2]//2000)*2+2:02},000"),("other",lambda r:"other above" if r[8] and r[8][2]>r[7][2] else "other below")):
    a,b=Counter(map(f,O)),Counter(map(f,Rr)); print(name,{k:(a[k],b[k]) for k in sorted(set(a)|set(b),key=lambda k:-a[k])})
