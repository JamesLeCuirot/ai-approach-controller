# The quicker guesses beside the ones as committed (5d038d1): every number, and the time.
import importlib.util,subprocess,time,numpy as np
from approach.data import ahead as N
src=subprocess.run(["git","show","5d038d1:approach/data/ahead.py"],capture_output=True,text=True).stdout; spec=importlib.util.spec_from_loader("old_ahead",None); O=importlib.util.module_from_spec(spec); exec(compile(src,"old_ahead","exec"),O.__dict__)
new=N.library("EGKK"); old=O.Ahead.__new__(O.Ahead); old.__dict__=new.__dict__; rng=np.random.default_rng(3)
for kind in N.KINDS:
    i=rng.choice(new.start[kind],1500,False); now=np.concatenate([new.at[kind][i],(new.at[kind][i]-new.at[kind][i-1])/N.STEP_S],1).astype(float); now+=rng.normal(0,1,now.shape)*(2,2,500,0.002,0.002,5)
    for what,f in (("next",lambda L:L.next(kind,now,120.0)),("next, drawn",lambda L:L.next(kind,now,120.0,7)),("spread",lambda L:L.spread(kind,now))):
        t=time.time(); a=f(old); ta=time.time()-t; t=time.time(); b=f(new); tb=time.time()-t; print(kind,what,"identical:",np.array_equal(a,b),"largest difference",float(np.nanmax(np.abs(a-b))),f"{ta:.2f} s -> {tb:.2f} s")
