import json, sys
from approach.airports import egkk
from approach.data.arrival_floors import floor_at
ap=egkk.load(); r="08R"
K=[json.loads(l) for l in open("/tmp/claude-0/s/673045013810/scratchpad/r3/kept/"+sys.argv[1]+".jsonl")]; step=int(sys.argv[3]); lo,hi=(float(x)*60 for x in sys.argv[4:6])
import inspect
inv=getattr(ap,"from_runway_frame",None) or getattr(ap,"runway_xy",None)
# along/lateral to x,y by solving with the frame of three points
o=ap.runway_frame(r,0,0); ex=ap.runway_frame(r,1,0); ey=ap.runway_frame(r,0,1); a,b=ex[0]-o[0],ey[0]-o[0]; c,d=ex[1]-o[1],ey[1]-o[1]; D=a*d-b*c
xy=lambda s,l:((d*(s-o[0])-b*(l-o[1]))/D,(-c*(s-o[0])+a*(l-o[1]))/D)
for cs in sys.argv[2].split(","):
    print(cs); n=0
    for k in K:
        if "pos" in k and cs in k["pos"] and lo<=k["t"]<=hi:
            n+=1
            if n%step==1 or step==1:
                p=k["pos"][cs]; x,y=xy(p[0],p[1]); f=floor_at("EGKK",r,x,y); print(f"  {k['t']/60:5.1f} along {p[0]:6.1f} lat {p[1]:6.1f} FL{p[2]/100:4.0f} floor {f/100:4.0f} {p[5]:5} cleared {str(p[6]):5} told hdg {p[8]:4} alt {p[9]} spd {p[10] if len(p)>10 else ''}")
        elif lo<=k["t"]<=hi and (k.get("guide")==cs or k.get("look")==cs): print("       ",{q:v for q,v in k.items() if q not in("t",)}, round(k["t"]/60,1))
