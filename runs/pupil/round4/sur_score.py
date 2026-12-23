"""The proposed standard beside today's on the five surprises: hours both have flown."""
import json,glob,os
R="/tmp/claude-0/s/673045013810/scratchpad/r3/gated/"; Q=("arrivals","landed","separation_losses","losses_with_departures","losses_with_others","close_calls","go_arounds","gaps_inside_minimum","minutes_per_arrival_all"); A={q:[0,0] for q in Q}; N=0
print(f"{'':10} hours  now / proposed: not landed, losses (arrivals+departures+others), close calls, go-arounds, pairs too close, minutes")
for s in ("closed","rate","emergency","storms","change"):
    k="change" if s=="change" else "plain"; D=[{os.path.basename(f):json.load(open(f)) for f in glob.glob(f"{R}sur_{a}_{s}/{k}/*.json")} for a in ("now","prop")]; H=sorted(set(D[0])&set(D[1])); T={q:[sum(d[h].get(q) or 0 for h in H) for d in D] for q in Q}
    for q in Q: A[q]=[x+y for x,y in zip(A[q],T[q])]
    N+=len(H); f=lambda T,n,i: f"{T['arrivals'][i]-T['landed'][i]} | {T['separation_losses'][i]}+{T['losses_with_departures'][i]}+{T['losses_with_others'][i]} | {T['close_calls'][i]} | {T['go_arounds'][i]} | {T['gaps_inside_minimum'][i]} | {T['minutes_per_arrival_all'][i]/max(n,1):.2f}"
    print(f"{s:10} {len(H):3}   now {f(T,len(H),0)}   proposed {f(T,len(H),1)}")
print(f"{'all':10} {N:3}   now {f(A,N,0)}   proposed {f(A,N,1)}   ({A['arrivals'][0]} arrivals)")
