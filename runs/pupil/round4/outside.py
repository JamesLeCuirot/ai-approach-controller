# Losses of separation with other traffic outside the kept region (RMAs + 10 NM): the AI's copies and the real arrivals, in the two recorded live hours. Positions as recorded, no projection.
import json,math,sys,glob,re
from shapely.ops import unary_union
from shapely import contains_xy
from approach.airports import egkk
from approach.live.traffic import LiveTraffic, Rows
from approach.data.other_traffic import AIRLINE_CS, OTHER_CEILING_FT, NEAR_RMA_NM
A=egkk.load(); SC="/tmp/claude-0/s/673045013810/scratchpad"; elev=max(r.elevation_ft for r in A.runways.values())
near=unary_union([A.rma(r).polygon for r in A.runways if A.rma(r) is not None]).buffer(NEAR_RMA_NM)
def interp(tr,ts,t):
    import bisect
    k=bisect.bisect_right(ts,t)
    if k==0 or k==len(ts) or ts[k]-ts[k-1]>40: return None
    a,b=tr[k-1],tr[k]; f=(t-a[0])/max(b[0]-a[0],1e-6); return tuple(a[i]+(b[i]-a[i])*f for i in (1,2,3))
def count(arr,oth,name):
    """arr: {cs: {t: (x,y,alt)}}; loss: under 3 NM (2.9) and 900 ft, above the tower's height; one per pair"""
    inn,out,out_t,all_t={}, {},0,0
    for cs,pts in arr.items():
        for t,(x,y,z) in pts.items():
            i=bool(contains_xy(near,x,y)); all_t+=1; out_t+=not i
            for o,(tr,ts) in oth.items():
                if o==cs or not ts or not ts[0]<=t<=ts[-1]: continue
                p=interp(tr,ts,t)
                if p and p[2]<=OTHER_CEILING_FT and p[2]>elev+1500 and abs(p[2]-z)<900 and math.hypot(p[0]-x,p[1]-y)<2.9:
                    kept=bool(contains_xy(near,p[0],p[1])); (inn if kept else out).setdefault((cs,o),[]).append((t,round(math.hypot(p[0]-x,p[1]-y),1),round(z-p[2])))
    out={k:v for k,v in out.items() if k not in inn}
    print(f"  {name}: arrivals {len(arr)}, share of their time outside the kept region {out_t/max(all_t,1):.0%}; losses inside {len(inn)}, outside {len(out)}",{k:(v[0][0],v[-1][0],min(q[1] for q in v)) for k,v in out.items()})
    return inn,out
for h in ("2026-12-06T1155","2026-12-06T1555"):
    files=sorted(glob.glob(f"{SC}/live_traffic/{h}_*.session.json"))+sorted(glob.glob(f"{SC}/noforechk/live_{h}*.session.json"))
    s0=json.load(open(files[0])); t0=s0["meta"]["t0_epoch"]; T=max(f["t"] for f in s0["frames"])
    L=LiveTraffic(A,t0); R=Rows(f"data/raw/live/egkk/{h}.jsonl")
    raw={}  # every aircraft's whole track by hex, whatever it is
    for row in R.until(t0+T+600):
        for x,_,_,p in row["new"]:
            L.add(x,p)
            if p[1] is None or p[3] is None or p[3]=="ground": continue
            raw.setdefault(x,[]).append((p[0]-t0,*A.grid.to_xy(p[1],p[2]),float(p[3]),(p[7] or "").strip()))
    kind={x:a["kind"] for x,a in L.seen.items()}; name={x:next((q[4] for q in reversed(v) if q[4]),x) for x,v in raw.items()}
    J=json.load(open(f"{SC}/shadow_hours/{h}/judged.json")); hand={r["hex"]:r for r in J if r.get("handed_over")}
    arrivals={x for x in raw if x in hand}; missed={x for x in raw if kind.get(x)=="arrival"}-arrivals; print("handed over",len(arrivals),"arrivals the spotter missed or outside the hour",len(missed)); deps={d["hex"] for d in L.whole["departures"] if d.get("hex")}|{x for x in raw if kind.get(x) in ("departure","at the airport")}
    oth={}
    for x,v in raw.items():
        if x in arrivals or x in missed or x in deps or not AIRLINE_CS.match(name[x]): continue
        v=sorted(v); oth[name[x]]=([q[:4] for q in v],[q[0] for q in v])
    print(h,"other airliners",len(oth))
    real={}
    for x in arrivals:
        v=sorted(raw[x]); tr,ts=[q[:4] for q in v],[q[0] for q in v]
        inside=[q for q in v if math.hypot(q[1],q[2])<=41]
        if len(inside)<10: continue
        for t in range(int(max(0,inside[0][0])),int(min(T,v[-1][0])),4):
            p=interp(tr,ts,t)
            if p and math.hypot(p[0],p[1])<=41: real.setdefault(name[x],{})[t]=p
    count(real,oth,"real controllers")
    for f in files:
        s=json.load(open(f)); arr={}
        for fr in s["frames"]:
            for a in fr["ac"]: arr.setdefault(a["cs"],{})[fr["t"]]=(a["x"],a["y"],a["alt"])
        count(arr,oth,("old " if "live_traffic" in f else "new ")+re.sub(".*/","",f)[:26])
