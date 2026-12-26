"""Quick new hours: every version beside the standard, on the hours both have: losses, close passes with departures and other traffic (away from the runway: the arrival at 3,000 ft or more), and what it costs; t of the differences."""
import glob, json, math, os, sys
S = "/tmp/claude-0/s/673045013810/scratchpad/r3/"; v = lambda r, k: float(r["row"].get(k) or 0); L = lambda a: {int(os.path.basename(f)[:-5]): json.load(open(f)) for f in glob.glob(f"{S}{a}/[0-9]*.json")}
near = lambda r, b: sum(1 for n in r["near"] if n[3] < b and n[5][2] >= 3000); P = "near80_" if sys.argv[1:2] == ["80"] else "near_"; sys.argv[1:2] = [] if P == "near80_" else sys.argv[1:2]; std = L(P + "std")
M = {"arrivals losses": lambda r: v(r, "separation_losses"), "traffic losses": lambda r: v(r, "losses_with_departures") + v(r, "losses_with_others"), "<3.3 away": lambda r: near(r, 3.3), "<3.6": lambda r: near(r, 3.6), "<4": lambda r: near(r, 4.0), "<4.5": lambda r: near(r, 4.5),
     "close calls": lambda r: v(r, "close_calls"), "go-arounds": lambda r: v(r, "go_arounds"), "pairs": lambda r: v(r, "gaps_inside_minimum"), "not landed": lambda r: v(r, "arrivals") - v(r, "landed"), "minutes": lambda r: v(r, "minutes_per_arrival_all")}
def t(d): m = sum(d) / len(d); s = math.sqrt(sum((x - m) ** 2 for x in d) / max(len(d) - 1, 1)); return m / (s / math.sqrt(len(d))) if s else 0.0
Q = {} if P == "near80_" else {int(k): q for k, q in json.load(open(S + "../r6/near_real.json")).items()}
if Q: print("real away from the runway:", {b: sum(1 for h in std for n in Q[h]["near"] if n[3] < b and n[5][2] >= 3000) for b in (2.9, 3.3, 3.6, 4.0, 4.5)})
for a in [P + "std"] + (sys.argv[1:] or sorted(os.path.basename(p) for p in glob.glob(S + P + "*") if os.path.basename(p) != P + "std")):
    A = L(a); H = sorted(set(A) & set(std))
    if H: print(f"{a:14} {len(H):2}h", " ".join(f"{n} {sum(f(A[h]) for h in H) / (len(H) if n == 'minutes' else 1):.{2 if n == 'minutes' else 0}f}" + ("" if a == P + "std" else f"({t([f(A[h]) - f(std[h]) for h in H]):+.1f})") for n, f in M.items()))
