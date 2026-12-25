# Heathrow's departures climbing out over the west of Gatwick: how well each library guesses them (place and height), on days in neither, and how often the real height is inside the tenth-to-tenth band.
import numpy as np,os
from approach.airports import egkk
from approach.data import ahead as H
from approach.benchmark import test_sessions
from approach.ai.pupil import sessions_of, PRACTICE_SEED
A=egkk.load(); L={"old library":H.Ahead("/tmp/claude-0/s/673045013810/scratchpad/wide/ahead_old.npz"),"new library":H.library("EGKK")}
no={s["hour"][0] for s in test_sessions()}|{s["hour"][0] for s in sessions_of(PRACTICE_SEED,48)}|set(L["new library"].days); days=sorted({f[:10] for f in os.listdir("data/real/egkk/other")}-no); print(len(days),"days")
r=[]
for d in days:
    for tr in H._tracks(d,"traffic",A):
        g=H._grid(tr)
        if not (g[:,2]<2500).any(): continue
        for k in range(1,len(g)-13,2):
            x,y,z=g[k]
            if np.isnan(g[k-1:k+13]).any() or not (-26<x<-2 and -8<y<20 and 1500<z<11000) or g[k,1]-g[k-1,1]>-0.3: continue  # southbound, west of Gatwick
            if (g[k,2]-g[k-1,2])*4<-200: continue
            r.append(np.concatenate([g[k],(g[k]-g[k-1])/15,g[k+1:k+13].ravel()]))
r=np.array(r); print(len(r),"moments"); r=r[np.random.default_rng(1).choice(len(r),min(4000,len(r)),False)]; now,true=r[:,:6],r[:,6:].reshape(len(r),12,3); near=(now[:,1]<8)
for name,lib in L.items():
    q=lib.next("traffic",now,120.0); s=lib.spread("traffic",now)
    for w,m in (("north of the RMA (y over 8)",~near),("nearer (y under 8)",near)):
        for k in (3,5,7,11):
            e=np.hypot(*(q[m,k,:2]-true[m,k,:2]).T); h=true[m,k,2]-q[m,k,2]; inside=(h>=s[m,k,0]-300)&(h<=s[m,k,1]+300)
            print(f"{name}, {w}, {15*(k+1):3d} s: place {np.median(e):.2f} NM (over 3: {np.mean(e>3):.0%}); height {np.median(np.abs(h)):.0f} ft (over 1,000: {np.mean(np.abs(h)>1000):.0%}); in the band {np.mean(inside):.0%}, band {np.median(s[m,k,1]-s[m,k,0]):.0f} ft wide")
