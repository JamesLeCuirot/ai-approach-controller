# The predictor on days not in its library (never the test or practice days): median error of place at 1, 2 and 5 minutes, old library beside new, on the new files' airliners.
import numpy as np,os,sys,time
from approach.airports import egkk
from approach.data import ahead as H
from approach.benchmark import test_sessions
from approach.ai.pupil import sessions_of, PRACTICE_SEED
A=egkk.load(); t=time.time(); new=H.Ahead(H.library_path("EGKK")); print("library loads in",round(time.time()-t,1),"s"); old=H.Ahead(sys.argv[1])
no={s["hour"][0] for s in test_sessions()}|{s["hour"][0] for s in sessions_of(PRACTICE_SEED,48)}|set(new.days); days=sorted({f[:10] for f in os.listdir("data/real/egkk/other")}-no)[:4]
rng=np.random.default_rng(1)
for kind in H.KINDS:
    r=[]
    for d in days:
        for tr in H._tracks(d,kind,A):
            g=H._grid(tr)
            for k in range(1,len(g)-20,4):
                if not np.isnan(g[k-1:k+21]).any() and g[k,2]>1500: r.append(np.concatenate([g[k],(g[k]-g[k-1])/15,g[k+1:k+21].ravel()]))
    r=np.array(r); r=r[rng.choice(len(r),min(len(r),2500),False)]; now,true=r[:,:6],r[:,6:].reshape(len(r),20,3); far=np.hypot(now[:,0],now[:,1])>28
    for n,lib in (("old",old),("new",new)):
        t=time.time(); q=lib.next(kind,now,120.0); e=np.hypot(*(q[...,:2]-true[...,:2]).transpose(2,0,1))
        for w,m in (("all",far|True),("over 28 NM out",far)):
            if m.sum()>50: print(kind,n,w,int(m.sum()),"median error NM at 1, 2, 5 min:",[round(float(np.median(e[m,k])),2) for k in (3,7,19)],f"{1000*(time.time()-t)/len(now):.2f} ms each")
