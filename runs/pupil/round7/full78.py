"""Round 7's 78 hours with the wake spacing right: the 40 on RECAT-EU days as flown with it (pipe109: wstd, wroom, wprop), the 38 on UK days, which it cannot change, as flown before (std, two, cost)."""
import json, math
SC = "/tmp/claude-0/s/673045013810/scratchpad"; G = SC + "/r3/gated/"; v = lambda r, k: float(r.get(k) or 0)
J = [(a, b) for a, b in json.load(open(SC + "/r6/surprises98.json"))] + [("none", h) for h in json.load(open(SC + "/r6/newhours.json"))]; W = {tuple(x) for x in json.load(open(SC + "/r6/recat78.json"))}
P = lambda a, k, h: f"{G}new_{a}/plain/{h}.json" if k == "none" else f"{G}sur98_{a}_{k}/{'change' if k == 'change' else 'plain'}/{h}.json"
V = (("std", "wstd"), ("two", "wroom"), ("cost", "wprop")); R = [[json.load(open(P(w if j in W else o, *j))) for j in J] for o, w in V]
K = {"<3.3 traffic": ("close_traffic",), "<4 traffic": ("close_traffic_133",), "<4.5 traffic": ("close_traffic_150",), "traffic losses": ("losses_with_departures", "losses_with_others"), "arrivals losses": ("separation_losses",), "all losses": ("losses_with_departures", "losses_with_others", "separation_losses"), "close calls": ("close_calls",), "pairs too close": ("gaps_inside_minimum",), "go-arounds": ("go_arounds",)}
def t(d): m = sum(d) / len(d); q = math.sqrt(sum((x - m) ** 2 for x in d) / (len(d) - 1)); return round(m / (q / math.sqrt(len(d))), 1) if q else 0.0
for name, I in (("all", range(len(J))), ("ordinary", [i for i, j in enumerate(J) if j[0] == "none"]), ("surprises", [i for i, j in enumerate(J) if j[0] != "none"])):
    n = sum(v(R[0][i], "arrivals") for i in I); print("==", name, len(list(I)), "hours", int(n), "arrivals, landed", [int(sum(v(r[i], "landed") for i in I)) for r in R])
    for q, ks in K.items():
        S = [[sum(v(r[i], k) for k in ks) for i in I] for r in R]; print(f"{q:16}", [int(sum(s)) for s in S], "t v std", [t([b - a for a, b in zip(S[0], s)]) for s in S[1:]], "count v none", t([b - a for a, b in zip(S[1], S[2])]))
    M = [[v(r[i], "minutes_per_arrival_all") for i in I] for r in R]; A = [v(R[0][i], "arrivals") for i in I]; print("minutes", [round(sum(m * a for m, a in zip(x, A)) / n, 2) for x in M], "t v std", [t([b - a for a, b in zip(M[0], x)]) for x in M[1:]], "count v none", t([b - a for a, b in zip(M[1], M[2])]))
print("short by a mile or more, RECAT days:", [(j, w, r.get("worst_gap_short_nm")) for (o, w), rr in zip(V, R) for j, r in zip(J, rr) if j in W and (r.get("worst_gap_short_nm") or 0) >= 0.3], "| UK days with a pair too close:", [(j, o) for (o, w), rr in zip(V, R) for j, r in zip(J, rr) if j not in W and r.get("gaps_inside_minimum")])
