# Flights whose saved positions cannot be true: how many points cannot be reached from the last good one at 800 kt (and half a mile).
import gzip,json,math,sys
from collections import Counter
from multiprocessing import Pool
from approach.airports import egkk
from approach.data import other_traffic as O
A=egkk.load(); days=open("/tmp/claude-0/s/673045013810/scratchpad/wide/days.txt").read().split()
def one(d):
    out=[]; new=json.load(gzip.open(f"data/real/egkk/other/{d}.json.gz"))
    for kind in ("other","gatwick_departure"):
        for e in new["aircraft"]:
            if e["kind"]!=kind or (kind=="other" and not O.AIRLINE_CS.match(e["callsign"].strip())): continue
            last=None; bad=0
            for p in e["track"]:
                x,y=A.grid.to_xy(p[1],p[2])
                if last and math.hypot(x-last[1],y-last[2])>800*max(p[0]-last[0],1)/3600+0.5: bad+=1; continue
                last=(p[0],x,y)
            if bad: out.append((kind,d,e["callsign"],e["type"],bad,len(e["track"])))
    n=sum(e["kind"]=="other" for e in new["aircraft"]); return out,n
if __name__=="__main__":
    R=Pool(4).map(one,days[::3]); L=[x for q,_ in R for x in q]; n=sum(m for _,m in R); print(len(R),"days,",n,"other tracks;",sum(x[0]=="other" for x in L),"with a jump; departures",sum(x[0]!="other" for x in L))
    b=lambda x: "1 point" if x[4]==1 else "under 10%" if x[4]/x[5]<0.1 else "10% or more"
    print(Counter((x[0],b(x)) for x in L)); print("worst airlines/types:",Counter(x[2][:3] for x in L if b(x)=="10% or more").most_common(10),Counter(x[3] for x in L if b(x)=="10% or more").most_common(6))
