"""Every kept hour flown in the last days: the landing gap behind each heavier aircraft against the wake spacing it needs (the follower's distance out as the one ahead lands)."""
import glob, json, os, sys
sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3"); os.environ.setdefault("ROOT", "/home/user/aac-lapse-fly")
from common import *
sys.path.insert(0, ROOT)
from datetime import date
from approach import wake
from approach.data.arrivals import load_day
S = dev_sessions(600, 1); rows = []
for f in sorted(glob.glob("/tmp/claude-0/s/673045013810/scratchpad/r3/kept/*_*.jsonl")):
    n = os.path.basename(f)[:-6]; h = next((int(x) for x in n.split("_") if x.isdigit()), None)
    if h is None or n.startswith(("prop", "none")): continue
    T = {a["callsign"]: a.get("type") or "A320" for a in load_day(date.fromisoformat(S[h]["hour"][0]), "EGKK")["arrivals"]}; tr = {}
    for l in open(f):
        k = json.loads(l)
        for cs, p in k.get("pos", {}).items(): tr.setdefault(cs, []).append((k["t"], p))
    land = sorted((t[-1][0], cs) for cs, t in tr.items() if t[-1][1][0] < 2 and t[-1][1][2] < 1000 and abs(t[-1][1][1]) < 1)
    for (ta, a), (tb, b) in zip(land, land[1:]):
        need = wake.spacing_nm(T.get(a, "A320"), T.get(b, "A320")); at = [p for t, p in tr[b] if t <= ta]
        if need > 3.01 and at: rows.append((round(at[-1][0] - tr[a][-1][1][0] - need, 2), n, a, T.get(a), b, T.get(b), need))
rows.sort(); print(len(rows), "pairs needing more than 3 NM;", sum(r[0] < 0 for r in rows), "inside it"); print(*rows[:14], sep="\n")
