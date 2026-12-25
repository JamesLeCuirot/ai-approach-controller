# The real controllers' losses with departures and other traffic on the 120 test hours, on the files as they are now, four at a time, beside the committed row (scoring real tracks only; nothing is flown).
import csv
from datetime import datetime,timezone
from multiprocessing import Pool
from approach.airports import egkk
from approach.data import other_traffic as O
from approach.benchmark import test_sessions, REAL_CSV
A=egkk.load()
def one(s):
    d,h=s["hour"]; start=datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp()+h*3600+s["offset_s"]; return s["id"],O.real_losses_with_traffic(d,A,start,start+3600)
if __name__=="__main__":
    old={int(r["session"]):r for r in csv.DictReader(open(REAL_CSV))}; new=dict(Pool(4).map(one,test_sessions(),chunksize=1)); n=lambda x:int(float(x or 0))
    print(len(new),"hours; arrivals",sum(r["arrivals"] for r in new.values()),"| departures",sum(r["losses_with_departures"] for r in new.values()),"committed",sum(n(r["losses_with_departures"]) for r in old.values()),"| other traffic",sum(r["losses_with_others"] for r in new.values()),"committed",sum(n(r["losses_with_others"]) for r in old.values()))
    print("hours that differ:",[(k,[p for p in r["pairs"] if p["kind"]=="others"]) for k,r in new.items() if (r["losses_with_departures"],r["losses_with_others"])!=(n(old[k]["losses_with_departures"]),n(old[k]["losses_with_others"]))])
