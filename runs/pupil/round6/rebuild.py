# rebuild.py <k> <n>: every n-th recorded day's other-traffic file from its area file, into aac-order; departures and private aircraft must equal the committed file's. One line a day in wide/rebuilt.txt.
import gzip,json,subprocess,sys
from datetime import date
from approach.airports import egkk
from approach.data import adsblol, other_traffic as O
A=egkk.load(); SC="/tmp/claude-0/s/673045013810/scratchpad/wide/"; days=open(SC+"days.txt").read().split()[int(sys.argv[1])::int(sys.argv[2])]
air=lambda e: bool(O.AIRLINE_CS.match((e["callsign"] or "").strip())); k=lambda e: json.dumps(e,sort_keys=True)
for d in days:
    D=date.fromisoformat(d); 
    if not adsblol.area_path("EGKK",D).is_file(): print(d,"NO AREA FILE",flush=True); continue
    old=json.loads(gzip.decompress(subprocess.run(["git","show",f"42fe69a:data/real/egkk/other/{d}.json.gz"],capture_output=True).stdout)); new=O.build_day(D,A)
    g=lambda x,f: sorted(k(e) for e in x["aircraft"] if f(e)); dep=lambda e: e["kind"]!="other"; prv=lambda e: e["kind"]=="other" and not air(e); al=lambda e: e["kind"]=="other" and air(e)
    lost={e["hex"] for e in old["aircraft"] if al(e)}-{e["hex"] for e in new["aircraft"] if al(e)}
    print(json.dumps({"day":d,"departures_same":g(old,dep)==g(new,dep),"private_same":g(old,prv)==g(new,prv),"departures":len(g(new,dep)),"airliners":[len(g(old,al)),len(g(new,al))],"points":[sum(len(e["track"]) for e in x["aircraft"] if al(e)) for x in (old,new)],"lost":sorted(lost),"mb":round(O.other_path("EGKK",D).stat().st_size/1e6,2)}),flush=True)
