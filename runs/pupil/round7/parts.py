"""The live hours by version: std, room (extra room and stepping in), prop (room and the shortfall counted): only sets of crews flown all three ways, then the look-ahead's climbs to aircraft cleared or within 18 NM."""
import glob, json, math, os, re, sys
D = "/tmp/claude-0/s/673045013810/scratchpad/r6/live_new/"; V = tuple(sys.argv[1:]) or ("std", "room", "prop"); v = lambda r, k: float(r.get(k) or 0)
def climbs(f, r):
    s = json.load(open(f)); F = {}
    for x in s["frames"]:
        for a in x["ac"]: F.setdefault(a["cs"], []).append((x["t"], a))
    n = 0
    for c in r["changes"]:
        if c.get("kind") != "alt" or c["aircraft"] not in F: continue
        a = min(F[c["aircraft"]], key=lambda p: abs(p[0] - c["t"]))[1]; n += (c["answer"] + 1) * 1000 > a["alt"] + 300 and math.hypot(a["x"], a["y"]) < 18
    return n
P = [(h, k) for h in ("1155", "1555") for k in "1234" if all(os.path.exists(f"{D}{x}_2026-12-06T{h}_{k}.json") and os.path.getsize(f"{D}{x}_2026-12-06T{h}_{k}.json") for x in V)]
for h in ("1155", "1555", None):
    Q = [p for p in P if h in (None, p[0])]
    if not Q: continue
    R = {x: [json.load(open(f"{D}{x}_2026-12-06T{a}_{k}.json")) for a, k in Q] for x in V}
    print(h or "both", len(Q), "sets of crews", {x: dict(losses=int(sum(v(r, k) for r in R[x] for k in ("separation_losses", "losses_with_departures", "losses_with_others"))), close=int(sum(v(r, "close_traffic_133") for r in R[x])), ga=int(sum(v(r, "go_arounds") for r in R[x])),
          minutes=round(sum(v(r, "minutes_per_arrival") for r in R[x]) / len(Q), 2), changes=sum(len(r["changes"]) for r in R[x]), late_climbs=sum(climbs(f"{D}{x}_2026-12-06T{a}_{k}.session.json", r) for (a, k), r in zip(Q, R[x]))) for x in V})
