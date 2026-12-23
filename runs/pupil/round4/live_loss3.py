# Any loss of separation with a departure or other traffic in a live hour's saved session: which pair, second by second, and what was known.
import json,math,sys
from approach.airports import egkk
from approach.live.traffic import LiveTraffic, Rows
from approach.sim.world import known
from approach.data.ahead import library
f,h=sys.argv[1],sys.argv[2]; A=egkk.load()
s=json.load(open(f)); t0=s["meta"]["t0_epoch"]; F={x["t"]:{a["cs"]:a for a in x["ac"]} for x in s["frames"]}; T=max(F)
def feed(want=None,times=()):
    L=LiveTraffic(A,t0); R=Rows(f"data/raw/live/egkk/{h}.jsonl"); out={}
    for t in range(0,int(T)+5,5):
        for row in R.until(t0+t+5):
            for x,_,_,p in row["new"]: L.add(x,p)
        if t in times:
            for a in L.seen.values():
                if a["cs"]==want: out[t]=(a["kind"],list(a["track"]))
    return L,out
L,_=feed()
def at(tr,t):
    for a,b in zip(tr,tr[1:]):
        if a[0]<=t<=b[0]: g=(t-a[0])/max(b[0]-a[0],1e-6); return tuple(a[i]+(b[i]-a[i])*g for i in (1,2,3))
own={a for x in F.values() for a in x}
for kind in ("departures","others"):
    W={}
    for d in L.whole[kind]: W.setdefault(d["cs"],[]).extend((p[0]-t0,*p[1:]) for p in d["track"])
    hits=[]
    for cs,tr in W.items():
        for t in F:
            if not tr or t<tr[0][0] or t>tr[-1][0]: continue
            p=at(tr,t)
            if p and p[2]>1700:
                hits+=[(t,c,cs) for c,a in F[t].items() if abs(a["alt"]-p[2])<900 and math.hypot(a["x"]-p[0],a["y"]-p[1])<2.9]
    hits.sort(); pairs={}
    for t,c,d in hits: pairs.setdefault((c,d),[]).append(t)
    print(kind,{k:(v[0],v[-1]) for k,v in pairs.items()})
    for (c,d),v in list(pairs.items())[:3]:
        if c==d: continue
        for t in sorted(F):
            if v[0]-120<=t<=v[-1]+20 and (t%20==0 or v[0]-8<=t<=v[-1]+8) and c in F[t]:
                p=at(W[d],t); a=F[t][c]
                if p: print("  ",t,c,(round(a["x"],1),round(a["y"],1)),a["alt"],a["vs"],"|",d,(round(p[0],1),round(p[1],1),round(p[2])),"|",round(math.hypot(a["x"]-p[0],a["y"]-p[1]),2),"NM",round(a["alt"]-p[2]),"ft")
        print("  told:",[(e["t"],e["kind"],e["text"][:140]) for e in s["events"] if e.get("cs")==c and v[0]-200<=e["t"]<=v[-1]+20])
        ts=[int(v[0]//5*5)-q for q in (120,90,60,30)]
        for t,(k,tr) in sorted(feed(d,ts)[1].items()):
            rows=[(q[0]-t0,*q[1:]) for q in tr]
            if not rows: continue
            past,vel=known(rows,max(t,rows[-1][0]) if rows[-1][0]>=t-30 else t,120.0)
            if not past: print("  at",t,"nothing known"); continue
            nx=library("EGKK").next("traffic" if kind=="others" else "departure",[(*past[-1][1:],*vel)],60.0)[0]
            print("  at",t,"known as",k,[round(z,1) for z in past[-1][1:]],"climb",round(vel[2]*60),"guess +60,+120",[[round(float(z),1) for z in nx[i]] for i in (5,11) if i<len(nx)],"really",[tuple(round(z,1) for z in at(W[d],t+q)) for q in (60,120) if at(W[d],t+q)])
