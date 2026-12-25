# What the old world gave of the four Heathrow departures: when and where their saved track began, and what "seen 120 s before it begins" said of them then, beside where they really were.
import gzip,json,subprocess,sys,os,math
sys.path.insert(0,"/tmp/claude-0/s/673045013810/scratchpad/r3")
from datetime import datetime,timezone
from approach.airports import egkk
from approach.data import other_traffic as O
from approach.sim.world import known
from approach.ai.pupil import sessions_of
from shapely import contains_xy
from shapely.ops import unary_union
A=egkk.load(); near=unary_union([A.rma(r).polygon for r in A.runways if A.rma(r) is not None]).buffer(10)
os.environ.setdefault("ROOT","/home/user/aac-quick-fly"); from common import dev_sessions
ss=dev_sessions(600,1)
for h,cs,t in ((18,"BAW109",2130),(20,"VLG23RG",656),(23,"BAW2KP",2224),(6,"BAW7MY",2122)):
    d,hr=ss[h]["hour"][:2]; start=datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp()+hr*3600+ss[h]["offset_s"]
    old=json.loads(gzip.decompress(subprocess.run(["git","show",f"42fe69a:data/real/egkk/other/{d}.json.gz"],capture_output=True).stdout)); new=json.load(gzip.open(f"data/real/egkk/other/{d}.json.gz"))
    tr={w:max(([(p[0]-start,*A.grid.to_xy(p[1],p[2]),O._alt(p[3]) or 0) for p in e["track"]] for e in x["aircraft"] if e["callsign"].strip()==cs and e["track"][0][0]-start<t<e["track"][-1][0]-start+5),key=len,default=None) for w,x in (("old",old),("new",new))}
    if not tr["old"] or not tr["new"]: print(h,cs,"not in",[k for k in tr if not tr[k]]); continue
    o,n=tr["old"],tr["new"]; r=O._at(n,t); print(f"hour {h} {cs}: old track begins {t-o[0][0]:.0f} s before the loss at ({o[0][1]:.1f}, {o[0][2]:.1f}) {o[0][3]:.0f} ft; the new one {t-n[0][0]:.0f} s before. The loss is in the old area:",bool(contains_xy(near,r[0],r[1])))
    for b in (110,60,20):
        q=o[0][0]-b; past,v=known(o,q,120.0); real=O._at(n,q)
        if past and real: print(f"   {b:3d} s before it begins the old world said ({past[-1][1]:.1f}, {past[-1][2]:.1f}) {past[-1][3]:.0f} ft, climbing {v[2]*60:.0f}; it was at ({real[0]:.1f}, {real[1]:.1f}) {real[2]:.0f} ft; the line led to its true place at entry")
