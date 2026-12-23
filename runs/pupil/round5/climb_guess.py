# How well a departure's (and other traffic's) height is guessed: the middle of its neighbours, and the spread between them. Days not in the library only; never the test days.
import numpy as np, sys, os, json
from approach.airports import egkk
from approach.data import ahead as H
from approach.benchmark import test_sessions
A=egkk.load(); L=H.library("EGKK")
test={s["hour"][0] for s in test_sessions()}
from approach.ai.pupil import sessions_of, PRACTICE_SEED
prac={s["hour"][0] for s in sessions_of(PRACTICE_SEED,48)}
have={f[:10] for f in os.listdir("data/real/egkk/other")}
days=sorted(have-set(L.days)-test-prac); print("days in the library",len(L.days),"| judged on",len(days),"| test",len(test),"practice",len(prac))
S=H.STEP_S; Q=(5,10,90,95)
def rows(kind):
    out=[]
    for d in days:
        for tr in H._tracks(d,kind,A):
            g=H._grid(tr)
            for k in range(1,len(g)-8,2):
                if np.isnan(g[k-1:k+9]).any(): continue
                out.append(np.concatenate([g[k],(g[k]-g[k-1])/S,g[k+1:k+9,2]]))
    return np.array(out)
def neighbours(kind,now):
    dist,idx=L.tree[kind].query(now*H.SCALE,k=H.NEIGHBOURS); i=L.start[kind][np.minimum(idx,len(L.start[kind])-1)]
    z=L.at[kind][i[...,None]+np.arange(1,9),2]-L.at[kind][i,2][:,:,None]; z[dist>H.FAR]=np.nan
    return np.where(np.maximum.accumulate(np.isnan(z),axis=2),np.nan,z)
rng=np.random.default_rng(1)
for kind in ("departure","traffic"):
    r=rows(kind); r=r[(r[:,2]>2000)&(r[:,2]<13000)]
    if len(r)>40000: r=r[rng.choice(len(r),40000,False)]
    now,true=r[:,:6],r[:,6:]-r[:,2:3]; z=neighbours(kind,now); n=(~np.isnan(z)).sum(1)
    ok=n[:,7]>=H.ENOUGH; mid=np.nanmedian(z,axis=1); q={p:np.nanpercentile(z,p,axis=1) for p in Q}
    fpm=now[:,5]*60
    for name,m in (("level (within 300 ft/min)",np.abs(fpm)<300),("climbing",fpm>=300),("descending",fpm<=-300)):
        m=m&ok
        if m.sum()<200: continue
        print(f"\n{kind}, {name}: {m.sum()} moments")
        for s in (1,3,5,7):
            e=true[m,s]-mid[m,s]; t=true[m,s]
            line=[f"{int((s+1)*S):4d} s: error of the middle, median {np.median(np.abs(e)):.0f} ft, over 1,000 ft {np.mean(np.abs(e)>1000):.0%} (higher than guessed {np.mean(e>1000):.0%})"]
            for a,b in ((10,90),(5,95)):
                lo,hi=q[a][m,s],q[b][m,s]; line.append(f"{a}-{b} band holds {np.mean((t>=lo-100)&(t<=hi+100)):.0%}, wide {np.median(hi-lo):.0f} (mean {np.mean(hi-lo):.0f}) ft, missed by over 1,000 {np.mean((t<lo-1000)|(t>hi+1000)):.1%}")
            print("  "+" | ".join(line))
