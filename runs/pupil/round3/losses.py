"""losses.py [arms]: every loss with traffic traced in the gated hours, and how far out what was told of the other aircraft was."""
import json,glob,os,sys
for a in sys.argv[1:] or ("seen_ahead","seen_std"):
    for f in sorted(glob.glob(f"/tmp/claude-0/s/673045013810/scratchpad/r3/gated/{a}/plain/*.json"),key=lambda f:int(os.path.basename(f)[:-5])):
        for l in json.load(open(f)).get("traffic_losses",[]):
            w=l["way"]; end=w[-1]["other"]
            print(a,os.path.basename(f)[:-5],l["kind"],int(l["t"]),l["arrival"],w[-1]["arrival"],l["other"],end,"known",max((q["before"] for q in w if q["told"] or q["other"]),default=0),"s; told less real",{q["before"]:(round(((q["told"][0]-end[0])**2+(q["told"][1]-end[1])**2)**.5,1),round(q["told"][2]-end[2])) for q in w if q["told"] and end and q["before"] in (30,60,90,120,150)})
